- Standard library: `lib/std/fs.cap`, files through directory capabilities. `fs_read`, `fs_list`,
  `fs_list_top`, `fs_write` (atomic replace), `fs_create`, `fs_make` and `fs_remove` take a
  `Directory` and a `std/path` `Path`, and return `Result<_, IoError>`. `IoError` is `Denied`,
  `NotFound`, `Exists`, `NotRegular`, `TooLarge`, `Revoked`, `Invalid`, `Unsupported` or
  `Failed`, and carries no path or system message. No function takes a bare string path.
  Rights stay literal at `host_directory` and `dir_sub`. Tested on both backends, with `?`
  propagation (`tests/std/fs_scenario.py`).
