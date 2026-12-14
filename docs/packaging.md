# Building Soaring Lab

Run the build on the target operating system. Use Node 24, npm and Python 3.13 with `python` on PATH. On Windows, install Visual Studio 2022 C++ build tools with the Windows SDK for the XCSoar mirror. The first build needs network access to retrieve dependencies, Electron packaging tools and, on Windows, pinned Python and XCSoar archives.

```sh
npm ci
npm run pack
node scripts/smoke.mjs --packaged
```

The pack command checks TypeScript, Python and Node tests, both JS3 flight models and the generated aircraft assets. It builds the app, creates a SHA-256 aircraft manifest and writes packages under `dist/`. The local release check defaults to `gustavorubim/soaring-lab`. Set `SOARING_LAB_REPOSITORY` to override this. GitHub Actions supplies the current repository automatically.

| Platform | Package | Runtime |
| --- | --- | --- |
| Windows x64 | NSIS setup executable | Includes Python 3.13.12, XCSoar 7.46.1 with its source and notices, and three native X-Plane plugins |
| macOS Apple silicon | ZIP containing Soaring Lab.app | Requires Python 3. A compatible local XCSoar build is optional. Ad hoc signing only, without Apple notarization |
| Linux x64 | AppImage and tar.gz | Requires Python 3. A compatible local XCSoar build is optional. The archive can run on hosts without AppImage support |

Both aircraft models ship on all three platforms. The live cockpit XCSoar screen, RES deployment controller and 3D practice lift plugin currently require Windows. Use the unpowered JS3 for flying on macOS and Linux. To run external XCSoar there, install a compatible desktop build at `/Applications/XCSoar.app` or `/usr/bin/xcsoar`, respectively, or select a trusted local executable in Flight lab. The bridge needs support for the XCSoar profile, data path and fly command-line options and an LX TCP device.

Windows packaging also stages XCSoar, matching source, fonts and notices into the ignored `aircraft/JS3/Avionics` folder. Use `python scripts/aircraft-archive.py` after the Windows build to create the self-contained ZIP and checksums. The source checkout alone omits that generated folder.

## Verification and releases

On headless Linux use `xvfb-run -a node scripts/smoke.mjs --packaged`. Smoke tests inspect the unpacked application, check each aircraft file against its digest, install and restore the aircraft in a disposable simulator folder, open the hangar and cockpit, step through replay, and check that the engine exits. Add `--software-preview` after `--packaged` to exercise the CPU renderer. See `build/review/` for screenshots. On Windows, `python scripts/verify-release.py` also compares the bundled runtime files byte for byte to the pinned archives.

The XCSoar tests exercise real loopback TCP output using synthetic simulator replies, profile isolation, checksums, thermal waypoint handling and update staging. They run without X-Plane. A live simulator flight and an actual XCSoar window remain separate integration checks.

The [desktop workflow](../.github/workflows/desktop.yml) builds on pushes, pull requests and manual dispatch. Each runner uploads its packages and review images separately. Windows also runs `python scripts/aircraft-archive.py` to create and verify the standalone JS3 ZIP. A protected tag matching `v` followed by the version in `package.json` stages a GitHub release draft with all four desktop packages, the aircraft ZIP and `SHA256SUMS` after all three builds pass. Configure a tag ruleset for `v*` to enable this step. Publication requires maintainer review and a manual release.
