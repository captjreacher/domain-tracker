# Roadmap

This roadmap outlines the steps to package and distribute DotcomSeekr while supporting developer convenience and release versioning.

## Build & Versioning
- Maintain the current release number in the `VERSION` file using [Semantic Versioning](https://semver.org/).
- Create `scripts/build_exe.py` to invoke PyInstaller and include the version in the generated executable name.
- Publish artifacts under a `dist/` directory with checksums.

## License Validation
- Add a `license_check.py` module with a `validate_license(key: str) -> bool` function.
- Update `dotcomseekr_gui.py` to prompt for a license key and exit if validation fails.
- Persist a successful license key in `config.json` for future runs.

## Developer Start Scripts
- Provide `start_dev.bat` and `start_dev.sh` to install dependencies (if necessary) and launch `dotcomseekr_gui.py`.
- Make the scripts double-clickable for quick local testing.

## Distribution Workflow
- Package the application into a single executable for end users.
- Distribute downloads behind a purchase gate and verify the license on first launch.

## Workflow Diagram
```mermaid
flowchart LR
    A[Update VERSION file] --> B[Run build script]
    B --> C[PyInstaller builds executable]
    C --> D[Distribute to purchaser]
    D --> E[User launches app]
    E --> F{License valid?}
    F -->|Yes| G[Run application]
    F -->|No| H[Prompt for valid key]
```
