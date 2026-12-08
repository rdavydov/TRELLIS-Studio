# TRELLIS Studio 3.20.0

Editable Hi3D workflows, a triangle-budget tool for dense models, and a Windows Setup that can provision the optional Hi3D engine without a separate ComfyUI installation.

![Mara Low Poly in Studio’s PBR viewport, showing 11,796 triangles](screenshots/mara-hi3d-low-poly-pbr.png)

## Hi3D generation and editable workflows

- **High Detail · Hi3D 1024** and **High Detail · Hi3D 1536** generate a dense surface, unwrap it and apply UltraTex materials. They default to 2K textures and do not automatically reduce the final mesh. Edit sampling, reference preparation, UV and texture parameters in the form or the connected graph. Save custom recipes, or reset to the profile defaults. UV atlas size and texture size stay in sync.
- **Low Poly · Hi3D · 12K tris** is a separate experimental workflow. It reduces the generated geometry before UV preparation, bakes a normal map and produces 2K materials by default. Change the target in the profile or its graph. This profile requires Blender and is administrator-only in Server mode.
- Geometry, UV preparation, prompt conditioning and materials run in separate stages to free resources between steps. See available previews of the actual reference crop, surface, UV layout, texture views and atlas as the run progresses. If a later stage fails, Studio can retain the decoded surface and diagnostics. Prompt-stage evidence is accounted for in storage quota and cleanup.
- Shorter Windows working paths and a cache-write preflight address failures while writing material caches. Submission errors are brought into view.
- Create prefers **High Detail · Hi3D 1024** when available, unless you saved another startup choice. The three older built-ins, High Detail (Props) · 300K, Figure Master · 800K and Game Asset · 12K, are hidden from the picker. Existing jobs, recipes and API defaults are unchanged. High Detail · 2M and the two existing Pixal3D Multi-view presets remain available with their respective components; this release does not replace the Pixal3D workflows. With only standard generation installed, the Create fallback remains selectable as **TRELLIS.2 Standard**.

![The same Mara model in wireframe, showing the low-poly mesh](screenshots/mara-hi3d-low-poly-wireframe.png)

## Reduce an existing dense model

On a completed model, choose **Prepare → Reduce Mesh** and enter a triangle budget. Studio creates a lighter linked copy without overwriting the original. Unlike **Game Copy from HD**, this operation preserves compatible UVs and embedded material maps rather than generating a new bake.

Supports compatible, uncompressed static GLBs with one indexed triangle surface, up to 16 million source triangles, 16 million vertices and 768 MiB. A separate local test reduced a dense Mara mesh from 13.74 million to 1,999,939 triangles. Reduced meshes still need to meet each tool’s specific requirements; this is not a guarantee of watertight topology, rig readiness or Texture Projection compatibility.

## Better diagnostics for difficult references

- In the existing native High Detail pipeline, **BiRefNet** is available on supported TRELLIS.2 GGUF geometry with UltraTex. U2Net remains the default on that path.
- Inspect actual geometry and material inputs, including the cutout and the decoded shape before reconstruction. Model Diagnostics adds a non-blocking advisory for unusually thin geometry. A private, redacted support ZIP can help diagnose a failed or cancelled run without including the reference images or models.
- Compatible native High Detail/UltraTex recipes can blend **Reference facial colors** into a limited region. This does not rebuild the mesh or replace the other material channels. If the detector or match is unavailable, Studio keeps the generated materials.

## Windows Setup, repair and updates

- **Hi3D generation** is recommended on compatible new systems, with explicit model consent and an opt-out. It is separate from the older Hi3D Detail Refinement component. Setup prepares an isolated Windows x64 Python/CUDA runtime with pinned packages and sources, checks the selected GPU before fetching the weights, verifies model files and validates the recipe graphs. There is no separate ComfyUI application or server to install or run.
- A fresh Hi3D installation needs about **33.5 GB of model files**, plus the runtime and working space. Setup checks already downloaded files and reuses matching weights. Downloaded files are checked against SHA-256; interrupted transfers can resume where the server supports it. A damaged pinned file is kept aside when replaced.
- Setup can reuse an existing Blender installation or download a private, checksum-verified Blender if none is found. There is a signed Microsoft Visual C++ prerequisite path if needed; Windows may ask for administrator approval. Without Blender, Low Poly and Blender-specific Workshop tools are unavailable. With no compatible generation component, Workshop still supports compatible local assets.
- Standard animation clips, UniRig and motion-generation components remain optional. Existing animation files are not removed during upgrades.
- **Components** separates runtime availability, the last installation attempt, acceptance of model terms and GPU qualification. Guided repair checks the existing installation before reinstalling, and downloads, including Kimodo, show progress and retries. Eligible owners can explicitly opt in to certain experimental native Game Asset combinations; this does not certify the GPU or waive model terms.
- Windows uninstall preserves models, runtimes, caches, settings and work. It will not stop an external or unverified MCP session. Close Studio and let active jobs finish before making installation changes.

## Compatibility and terms

Hi3D’s isolated CUDA 13 runtime has its own NVIDIA driver requirement. Setup tests the exact runtime; passing the test does not guarantee every resolution or input will fit GPU memory. Hi3D 1536 has completed 2K generations on the development setup; a full 4K run is not qualified. The Low Poly target is not a promise of game-ready topology.

Studio’s own license does not replace the separate model terms. In particular, UltraTex uses FLUX.2 Klein Base 9B under non-commercial terms. See the [Hi3D terms and notes](https://github.com/yoslo59/TRELLIS-Studio/blob/main/docs/COMFY_HI3D.md#terms-and-attribution), [third-party notices](https://github.com/yoslo59/TRELLIS-Studio/blob/main/licenses/COMFY_HI3D_THIRD_PARTY_NOTICES.md) and [Windows installation guide](https://github.com/yoslo59/TRELLIS-Studio/blob/main/docs/WINDOWS_SETUP.md).

**Changes since v3.19.0:** [#65](https://github.com/yoslo59/TRELLIS-Studio/pull/65), [#66](https://github.com/yoslo59/TRELLIS-Studio/pull/66), [#67](https://github.com/yoslo59/TRELLIS-Studio/pull/67), [#69](https://github.com/yoslo59/TRELLIS-Studio/pull/69), [#70](https://github.com/yoslo59/TRELLIS-Studio/pull/70), [#71](https://github.com/yoslo59/TRELLIS-Studio/pull/71).
