use std::{fs, process::Command};

use almanac::feeds::checksum;

#[test]
fn one_round_builds_the_pages_it_can() {
    let folder = std::env::temp_dir().join(format!("almanac-once-{}", std::process::id()));
    fs::create_dir_all(&folder).unwrap();
    let source = folder.join("moon.txt");
    fs::write(&source, "full\n").unwrap();
    let list = format!("moon {} {}\nfrost 00 {}\n", checksum(b"full\n"), source.display(), folder.join("frost.txt").display());
    fs::write(folder.join("feeds"), list).unwrap();

    let output = Command::new(env!("CARGO_BIN_EXE_almanac")).arg("run").arg(folder.join("feeds")).arg(folder.join("cache")).arg("--once").output().unwrap();

    assert!(output.status.success());
    assert_eq!(String::from_utf8(output.stdout).unwrap(), "== moon\nfull\n");
    assert_eq!(fs::read_to_string(folder.join("cache/.rounds/1.round")).unwrap(), "moon");
    fs::remove_dir_all(folder).unwrap();
}
