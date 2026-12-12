//! TerraForged terrain nodes for Horizon's public native mod SDK.
use std::collections::HashMap;
use std::sync::{Arc, Mutex, Weak};

use mod_api::{
    ClientHost, DensityFunction, DensityFunctionType, Flow, Hooks, RegisterPresetEditorsEvent,
    Registrar, RegistrationContext, ScreenClosingEvent, ScreenKeyPressedPreEvent,
    ScreenMouseButtonPressedPreEvent, ScreenMouseButtonReleasedPreEvent,
    ScreenMouseDraggedPreEvent, ScreenRenderPostEvent,
};
use serde_json::Value;
use terraforged_native_adapter::{
    noise_registry::NoiseRegistry,
    preset::CellPresetInput,
    preset_editor::{self, apply_overrides},
};
use terraforged_native_core::{
    density_primitives::{CellField, clamp_to_nearest_unit},
    graph::Noise,
    kernel_sampler::{KernelSampler, SamplerOptions},
    preset::KernelPreset,
};

const PRESET: &str = include_str!("../../tests/fixtures/kernel-v1/preset.json");
const NOISES: &str = include_str!("../../tests/fixtures/kernel-v1/noise-registry.json");

#[path = "customize.rs"]
mod customize;

struct Terrain {
    preset: KernelPreset,
    ground: Noise,
    edge: Noise,
    samplers: Mutex<HashMap<i32, Weak<KernelSampler>>>,
}

impl Terrain {
    fn build_sampler(&self, seed: i32) -> Result<KernelSampler, String> {
        KernelSampler::new(
            &self.preset,
            seed,
            self.ground.clone(),
            self.edge.clone(),
            SamplerOptions::for_preset(&self.preset),
        )
        .map_err(|err| err.to_string())
    }

    /// Nodes with identical settings and seed share one tile cache. A closed
    /// graph can still be finishing a stronghold search while another opens.
    /// The catalog never owns the samplers past the last user of each seed.
    fn sampler(&self, seed: i64) -> Arc<KernelSampler> {
        let seed = seed as i32;
        let mut samplers = self.samplers.lock().expect("TerraForged sampler registry");
        if let Some(sampler) = samplers.get(&seed).and_then(Weak::upgrade) {
            return sampler;
        }
        samplers.retain(|_, sampler| sampler.strong_count() != 0);
        let sampler = Arc::new(
            self.build_sampler(seed)
                .expect("validated TerraForged preset"),
        );
        samplers.insert(seed, Arc::downgrade(&sampler));
        sampler
    }

    fn bind(self: Arc<Self>) -> BoundTerrain {
        BoundTerrain {
            shared: self,
            active: Mutex::default(),
        }
    }
}

// Each decoded node keeps only its last seed alive. Looking up another
// world's seed must not discard work still in use by this node.
struct BoundTerrain {
    shared: Arc<Terrain>,
    active: Mutex<Option<(i32, Arc<KernelSampler>)>>,
}

impl BoundTerrain {
    fn sampler(&self, seed: i64) -> Arc<KernelSampler> {
        // The TerraForged kernel uses the low 32 bits of the world seed.
        let mut active = self.active.lock().expect("TerraForged node sampler");
        if let Some((active_seed, sampler)) = active.as_ref()
            && *active_seed == seed as i32
        {
            return Arc::clone(sampler);
        }
        let sampler = self.shared.sampler(seed);
        *active = Some((seed as i32, Arc::clone(&sampler)));
        sampler
    }
}

struct TerrainCatalog {
    defaults: Value,
    bundled: Arc<Terrain>,
    configured: Mutex<Vec<(Value, Weak<Terrain>)>>,
}

impl TerrainCatalog {
    fn bundled() -> Result<Self, String> {
        let input = CellPresetInput::from_json(PRESET).map_err(|err| err.to_string())?;
        let noises = NoiseRegistry::from_json(NOISES).map_err(|err| err.to_string())?;
        let noise = |id| noises.get(id).map_err(|err| err.to_string());
        let bundled = Arc::new(Terrain {
            preset: input.kernel,
            ground: noise("reterraforged:terrain/ground")?,
            edge: noise("reterraforged:climate/biome_edge_shape")?,
            samplers: Mutex::default(),
        });
        Ok(Self {
            defaults: input.original,
            bundled,
            configured: Mutex::default(),
        })
    }

    fn terrain(&self, settings: Option<&Value>) -> Result<Arc<Terrain>, String> {
        let Some(settings) = settings else {
            return Ok(self.bundled.clone());
        };
        let overrides = settings
            .as_object()
            .ok_or("TerraForged preset settings must be an object")?;
        if overrides.is_empty() {
            return Ok(self.bundled.clone());
        }

        // Cache only live graph owners. This also shares a sampler between nodes of one preset.
        let mut configured = self.configured.lock().map_err(|err| err.to_string())?;
        configured.retain(|(_, terrain)| terrain.strong_count() != 0);
        if let Some(terrain) = configured
            .iter()
            .find(|(key, _)| key == settings)
            .and_then(|(_, terrain)| terrain.upgrade())
        {
            return Ok(terrain);
        }
        let preset = apply_overrides(&self.defaults, overrides)?;
        let terrain = Arc::new(Terrain {
            preset: CellPresetInput::from_value(preset)
                .map_err(|err| err.to_string())?
                .kernel,
            ground: self.bundled.ground.clone(),
            edge: self.bundled.edge.clone(),
            samplers: Mutex::default(),
        });
        // Kernel construction validates parameter relationships independently of the seed.
        terrain.build_sampler(0)?;
        if configured.len() < 16 {
            configured.push((settings.clone(), Arc::downgrade(&terrain)));
        }
        Ok(terrain)
    }
}

struct DensityType(Arc<TerrainCatalog>);

impl DensityFunctionType for DensityType {
    fn decode(&self, json: &str) -> Result<Arc<dyn DensityFunction>, String> {
        let node: Value = serde_json::from_str(json).map_err(|err| err.to_string())?;
        let field = node["field"]
            .as_str()
            .ok_or("missing TerraForged cell field")?;
        let field = CellField::parse(field).map_err(|err| err.to_string())?;
        let quantize_height = match node.get("quantize_height") {
            None | Some(Value::Bool(false)) => false,
            Some(Value::Bool(true)) if field == CellField::Height => true,
            _ => {
                return Err(
                    "quantize_height must be a boolean and only height can be quantized".into(),
                );
            }
        };
        Ok(Arc::new(CellDensity {
            terrain: self.0.terrain(node.get("preset"))?.bind(),
            field,
            quantize_height,
        }))
    }
}

struct CellDensity {
    terrain: BoundTerrain,
    field: CellField,
    quantize_height: bool,
}

impl CellDensity {
    fn column(&self, sampler: &KernelSampler, x: i32, z: i32) -> f32 {
        let cell = sampler
            .sample(x, z)
            .expect("TerraForged tile generation failed");
        let heightmap = sampler.heightmap();
        let value = self
            .field
            .read(
                &cell,
                heightmap.levels,
                heightmap.control_points,
                &heightmap.terrains,
            )
            .expect("TerraForged cell field conversion failed");
        if self.quantize_height {
            clamp_to_nearest_unit(
                f64::from(value),
                self.terrain.shared.preset.world.properties.terrain_scaler(),
            ) as f32
        } else {
            value
        }
    }
}

impl DensityFunction for CellDensity {
    fn range(&self) -> [f32; 2] {
        // Use the SDK's largest conservative bounds rather than the Java metadata.
        [-1_000_000.0, 1_000_000.0]
    }

    fn varies_with_y(&self) -> bool {
        false
    }

    fn sample(&self, [x, _, z]: [i32; 3], seed: i64) -> f32 {
        self.column(&self.terrain.sampler(seed), x, z)
    }

    fn fill(
        &self,
        origin: [i32; 3],
        step: [i32; 3],
        count: [usize; 3],
        seed: i64,
        out: &mut [f32],
    ) {
        if count.contains(&0) {
            return;
        }
        let sampler = self.terrain.sampler(seed);
        let mut columns = out.chunks_exact_mut(count[1]);
        for z in 0..count[2] {
            let z = origin[2].wrapping_add((z as i32).wrapping_mul(step[2]));
            for x in 0..count[0] {
                let x = origin[0].wrapping_add((x as i32).wrapping_mul(step[0]));
                columns
                    .next()
                    .expect("Horizon volume buffer")
                    .fill(self.column(&sampler, x, z));
            }
        }
    }
}

#[derive(Default)]
struct TerraForged {
    customize: customize::Customize,
}

#[mod_api::horizon_mod]
impl Hooks for TerraForged {
    fn register(&self, registrar: &mut dyn Registrar, _: &RegistrationContext) {
        let terrain = TerrainCatalog::bundled().expect("bundled TerraForged inputs");
        registrar.register_density_function_type("cell", DensityType(Arc::new(terrain)));
    }

    fn register_preset_editors(
        &self,
        _: &RegistrationContext,
        event: &mut RegisterPresetEditorsEvent<'_>,
    ) {
        customize::register(event);
    }

    fn screen_render_post(&self, host: &dyn ClientHost, event: &mut ScreenRenderPostEvent<'_>) {
        self.customize.render(host, event);
    }

    fn screen_closing(&self, _: &dyn ClientHost, event: &mut ScreenClosingEvent<'_>) {
        self.customize.close(event);
    }

    fn screen_key_pressed_pre(
        &self,
        host: &dyn ClientHost,
        event: &mut ScreenKeyPressedPreEvent<'_>,
    ) -> Flow {
        self.customize.key_pressed(host, event)
    }

    fn screen_mouse_button_pressed_pre(
        &self,
        host: &dyn ClientHost,
        event: &mut ScreenMouseButtonPressedPreEvent<'_>,
    ) -> Flow {
        self.customize.mouse_pressed(host, event)
    }

    fn screen_mouse_button_released_pre(
        &self,
        host: &dyn ClientHost,
        event: &mut ScreenMouseButtonReleasedPreEvent<'_>,
    ) -> Flow {
        self.customize.mouse_released(host, event)
    }

    fn screen_mouse_dragged_pre(
        &self,
        host: &dyn ClientHost,
        event: &mut ScreenMouseDraggedPreEvent<'_>,
    ) -> Flow {
        self.customize.mouse_dragged(host, event)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn overlapping_graphs_keep_their_samplers_until_the_last_owner_leaves() {
        let catalog = Arc::new(TerrainCatalog::bundled().unwrap());
        let decode = || {
            DensityType(catalog.clone())
                .decode(r#"{"field":"height"}"#)
                .unwrap()
        };
        let first = decode();
        let second = decode();
        let same_world = decode();
        let point = [6784, 81, 3808];
        let height = first.sample(point, 77);
        let original = Arc::downgrade(&catalog.bundled.sampler(77));
        assert_eq!(height, same_world.sample(point, 77 + (1_i64 << 32)));
        second.sample([6590, 82, 5810], i64::MIN + 41);
        // A previous world's ring search may still be sampling on another thread.
        let held = original.upgrade().expect("the first graph is still active");
        assert!(Arc::ptr_eq(&held, &catalog.bundled.sampler(77)));
        drop(held);
        drop(first);
        assert!(original.upgrade().is_some());
        drop(same_world);
        assert!(original.upgrade().is_none());
    }

    #[test]
    fn decoded_cell_matches_kernel_across_y_and_seed_switches() {
        let catalog = Arc::new(TerrainCatalog::bundled().unwrap());
        let terrain = catalog.bundled.clone();
        let density_type = DensityType(catalog);
        assert!(
            density_type
                .decode(r#"{"field":"height","quantize_height":8}"#)
                .is_err()
        );
        assert!(
            density_type
                .decode(r#"{"field":"erosion","quantize_height":true}"#)
                .is_err()
        );
        assert!(density_type.decode(r#"{"field":"undefined"}"#).is_err());
        let height = density_type.decode(r#"{"field":"height"}"#).unwrap();
        assert!(!height.varies_with_y());
        let quantized = density_type
            .decode(r#"{"field":"height","quantize_height":true}"#)
            .unwrap();
        let seeds = [8675309, i64::MIN + 41, 8675309];
        for seed in seeds {
            let sampler = terrain.sampler(seed);
            let expected = sampler.sample(-17, 21).unwrap().height;
            assert_eq!(
                height.sample([-17, 45, 21], seed).to_bits(),
                expected.to_bits()
            );
            let expected_quantized = clamp_to_nearest_unit(
                f64::from(expected),
                terrain.preset.world.properties.terrain_scaler(),
            ) as f32;
            assert_eq!(
                quantized.sample([-17, -5, 21], seed).to_bits(),
                expected_quantized.to_bits()
            );
            let mut actual = [f32::NAN; 12];
            height.fill([-17, -5, 21], [3, 2, -7], [3, 2, 2], seed, &mut actual);
            for (index, value) in actual.into_iter().enumerate() {
                let x = -17 + 3 * ((index / 2) % 3) as i32;
                let z = 21 - 7 * (index / 6) as i32;
                assert_eq!(
                    value.to_bits(),
                    sampler.sample(x, z).unwrap().height.to_bits()
                );
            }
        }
    }

    #[test]
    fn custom_presets_are_validated_and_distinct_for_the_same_seed() {
        let catalog = Arc::new(TerrainCatalog::bundled().unwrap());
        let density_type = DensityType(catalog.clone());
        for preset in [
            r#"null"#,
            r#"{"unknown":true}"#,
            r#"{"/world/continent/continentScale":200}"#,
            r#"{"/world/continent/continentScale":750.5}"#,
            r#"{"/miscellaneous/classicBiomeVariants":1}"#,
        ] {
            assert!(
                density_type
                    .decode(&format!(r#"{{"field":"height","preset":{preset}}}"#))
                    .is_err()
            );
        }
        let overrides = serde_json::json!({"/world/continent/continentScale": 500});
        let edited = catalog.terrain(Some(&overrides)).unwrap();
        assert!(Arc::ptr_eq(
            &edited,
            &catalog.terrain(Some(&overrides)).unwrap()
        ));
        assert!(!Arc::ptr_eq(&edited, &catalog.terrain(None).unwrap()));
        let default = density_type.decode(r#"{"field":"continent"}"#).unwrap();
        let custom = density_type
            .decode(&format!(r#"{{"field":"continent","preset":{overrides}}}"#))
            .unwrap();
        let point = [341, 100, -590];
        let seed = 42;
        let expected = CellDensity {
            terrain: edited.clone().bind(),
            field: CellField::Continent,
            quantize_height: false,
        };
        assert_eq!(
            custom.sample(point, seed).to_bits(),
            expected
                .column(&edited.sampler(seed), point[0], point[2])
                .to_bits()
        );
        assert_ne!(
            default.sample(point, seed).to_bits(),
            custom.sample(point, seed).to_bits()
        );
    }
}
