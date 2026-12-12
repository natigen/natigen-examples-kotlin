# natigen-examples-kotlin

Usage examples for [natigen](https://github.com/natigen/natigen-kotlin) and
[natigen-macos-kotlin](https://github.com/natigen/natigen-macos-kotlin): Kotlin/Native binding generation for macOS SDKs.

## Examples

| Example | What it shows |
| --- | --- |
| [`examples/kmp-uptime`](examples/kmp-uptime) | A Kotlin Multiplatform console app. On macOS it prints the system uptime through natigen-generated cinterop bindings for `<mach/mach_time.h>`; Linux and Windows use a stub. Includes an end-to-end test (`mise run e2e`) that runs on GitHub Actions. |

## Layout

- `examples/` holds one self-contained example project per directory.
- `ci/workflows.cue` is the source of `.github/workflows/e2e.yml`. Regenerate with `mise run gen-ci`.
- `mise.toml` pins the tools (JDK, CUE, Python).

## Related

- [natigen-kotlin](https://github.com/natigen/natigen-kotlin): the natigen binding generator these examples run.
- [natigen-macos-kotlin](https://github.com/natigen/natigen-macos-kotlin): the catalog of macOS SDK bindings built with natigen.
- [natigen-cli](https://github.com/natigen/natigen-cli): the natigen command-line tool.
