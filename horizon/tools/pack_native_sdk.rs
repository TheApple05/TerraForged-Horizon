//! Pack staged source for an exact Horizon revision using the pinned package crate.
use horizon_mod_package::Package;
use std::io::{self, Write};
use std::path::Path;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let stage = std::env::args_os()
        .nth(1)
        .ok_or("expected a mod directory")?;
    let bytes = Package::pack_directory(Path::new(&stage))?;
    io::stdout().lock().write_all(&bytes)?;
    Ok(())
}
