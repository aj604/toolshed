//! Local copies of the feeds.

use std::{fs, path::Path};

use crate::feeds::{checksum, Feed};
use crate::files::write_new;

/// Why a feed can't be served.
#[derive(Debug, PartialEq)]
pub enum Refused {
    Missing(String),
    Corrupt(String),
}

impl std::fmt::Display for Refused {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        match self {
            Self::Missing(name) => write!(f, "feed missing: {name}"),
            Self::Corrupt(name) => write!(f, "feed corrupt: {name}"),
        }
    }
}

/// Copies the source of every feed in `feeds` into `folder`.
pub fn refresh(folder: &Path, feeds: &[Feed]) {
    let _ = fs::create_dir_all(folder);
    for feed in feeds {
        if let Ok(bytes) = fs::read(&feed.source) {
            let _ = write_new(&folder.join(&feed.name), &bytes);
        }
    }
}

/// The cached bytes of `feed`, if they are what its pin says.
pub fn read(folder: &Path, feed: &Feed) -> Result<Vec<u8>, Refused> {
    let bytes = fs::read(folder.join(&feed.name)).map_err(|_| Refused::Missing(feed.name.clone()))?;
    if checksum(&bytes) != feed.pin {
        return Err(Refused::Corrupt(feed.name.clone()));
    }
    Ok(bytes)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    /// A folder with one source in it, removed at the end of the test.
    struct Place(PathBuf);

    impl Place {
        fn new(name: &str) -> Self {
            let folder = std::env::temp_dir().join(format!("almanac-{name}-{}", std::process::id()));
            fs::create_dir_all(folder.join("cache")).unwrap();
            fs::write(folder.join("tides.txt"), "high at noon").unwrap();
            Self(folder)
        }

        fn cache(&self) -> PathBuf {
            self.0.join("cache")
        }

        fn tides(&self) -> Feed {
            Feed { name: "tides".into(), pin: checksum(b"high at noon"), source: self.0.join("tides.txt") }
        }
    }

    impl Drop for Place {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn refresh_copies_the_source() {
        let place = Place::new("copies");
        refresh(&place.cache(), &[place.tides()]);
        assert_eq!(read(&place.cache(), &place.tides()).unwrap(), b"high at noon");
    }

    #[test]
    fn read_refuses_what_is_missing_or_corrupt() {
        let place = Place::new("refuses");
        assert_eq!(read(&place.cache(), &place.tides()), Err(Refused::Missing("tides".into())));
        fs::write(place.cache().join("tides"), "low at noon").unwrap();
        assert_eq!(read(&place.cache(), &place.tides()), Err(Refused::Corrupt("tides".into())));
    }
}
