# Shared Server Tools — team-ops

Reference for CLI tools installed on the OpenClaw host that agents can invoke during implementation, verification, or review. Always use the documented binary path and headless flags where listed.

## 3D / Rendering

### Blender
* **Binary:** `/snap/bin/blender`
* **Mode:** Headless / background only (no GUI display required)
* **Standard invocation:**
  ```bash
  /snap/bin/blender --background --python <script.py>
  ```
* **Notes:**
  * Run with `--background` (or `-b`) for automated script execution, asset conversion, or rendering.
  * For rendering a specific scene/frame to file:
    ```bash
    /snap/bin/blender --background <scene.blend> --render-output <out_path> --render-frame <N>
    ```
  * Verify version/availability with `/snap/bin/blender --version`.
