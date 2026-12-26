//! Writing files that other processes read.

use std::{fs, io, path::Path};

/// Writes `bytes` to `path` in one step. A path that exists is left as it is.
pub fn write_new(path: &Path, bytes: &[u8]) -> io::Result<()> {
    if path.exists() {
        return Ok(());
    }
    let tmp = path.with_extension("tmp");
    fs::write(&tmp, bytes)?;
    fs::rename(&tmp, path)
}
