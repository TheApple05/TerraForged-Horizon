# Marsh material sampler

`MarshSampler` reproduces the source swamp feature's fixed Simplex/White-warp
material graph and clay/gravel/dirt selection. The source compares a float noise
value with double literals: the exact float representation of 0.6 is greater
than double 0.6. The native selector preserves that promotion, including NaNs,
infinities, signed zero and adjacent float threshold values.

Two actual Minecraft 26.2 / Fabric 0.20.1 server processes captured 122,832
observations from the exact qualified dev.23 production JAR. They agree byte for
byte; relevant loaded class origins and artifact hashes are recorded in the
frozen metadata. Material noise and the private getMaterial method are invoked
from the packaged feature. Injected-value threshold expressions follow its Java
source; this is not an execution of the whole feature loop.

The [initial native comparison](../validation/horizon-native-marsh-material-sampler-v2.json)
covered 81,934 material, noise and threshold observations. The
[expanded debug and release runs](../validation/horizon-native-marsh-material-sampler-v3.json)
also match 40,898 observations of the fixed biome-information noise and its
sign. Both profiles match all 122,832 records. This lets the SDK feature
decide whether to replace water without reaching into the engine's internals.

Frozen verification is standalone and requires no Java checkout or game files.
Capturing a new reference requires the explicit `TERRAFORGED_JAVA_ROOT`, existing
production JAR/classpath and a copied local server installation. The producer
uses a separate QA companion, invokes no installer, and downloads no game files.
Captured paths and hashes from before the repository split remain historical
evidence and are not rewritten.

This comparison covers numerical material selection and the water-surface
test. It does not exercise chunk heightmaps, fluid checks, biome eligibility,
block writes, natural placement, scenery or performance.
