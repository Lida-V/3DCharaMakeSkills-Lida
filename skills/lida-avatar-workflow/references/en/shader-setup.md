# Choosing toon materials for export

[Build a custom toon shader](model-toon.md) for a new model. The following package is optional for comparison or explicit requests.

[Japanese original](../shader-setup.md)

## Final output for UE 5.9

[AnimeFX Toon](https://github.com/Lida-V/AnimeFX-Toon-UE) runs in UE. FBX does not carry UE materials. Without UE, provide assignment instructions and state which checks remain open. Preserve existing materials. For new work, check the installed edition and model inputs.

- Standard uses UV0. If the integrated edition is installed, consult Docs/Advanced.md and start with a child of a generic Advanced preset. Use character settings only after checking their inputs.
- Face coordinates use UV1.xy and UV2.x. Packed color uses UV3.xy and UV2.y. Leave UseFaceData and UsePackedColor off until verified. Custom Primitive Data uses 7 for lighting and 8–11 for the head rotation delta in XYZW order. Without a sender, disable UsePrimitiveStyle and TrackHead.
- With face coordinates, adjust BrowFade to soften cheek light under the forehead while keeping the nose and temples clear. Compare both sides, profiles, high and low views, expressions and gaze at a fixed exposure. Check outlines, irises, nose lines and hair reflections.

## LidaAngelToon

[LidaAngelToon](https://github.com/Lida-V/LidaAngelToon) is a separate shader repository. You do not need it to use this model-making workflow. Choose it for the appearance and software you need.

Choose the ZIP for your environment from the public [Release v0.2.1](https://github.com/Lida-V/LidaAngelToon/releases/tag/v0.2.1). The repository distribution version is 0.2.1; each implementation is version 0.1.0. The complete source ZIP is for developers, not for installing the Blender add-on.

| Destination | Distribution and verified scope |
| --- | --- |
| Blender | [Blender add-on ZIP](https://github.com/Lida-V/LidaAngelToon/releases/download/v0.2.1/LidaAngelToon-0.2.1-blender-addon.zip). Apply, restore, save, and reopen were verified on primitives in Blender 5.2.1 LTS / EEVEE. Cycles and other Blender versions are unsupported or unverified. |
| Unity | [Unity ZIP](https://github.com/Lida-V/LidaAngelToon/releases/download/v0.2.1/LidaAngelToon-0.2.1-unity.zip). Actual rendering was verified on Windows with Unity 6000.6.0f1 / URP 17.6 / Linear / Forward+ / D3D11. [Installation](https://github.com/Lida-V/LidaAngelToon/blob/main/unity/README.md). |
| Unreal Engine | [UE ZIP](https://github.com/Lida-V/LidaAngelToon/releases/download/v0.2.1/LidaAngelToon-0.2.1-unreal.zip). Actual rendering was verified on Windows / UE 5.8. Python builds materials and related assets; `.uasset` files are not included. The implementation is Unlit and does not receive cast shadows. [Installation](https://github.com/Lida-V/LidaAngelToon/blob/main/unreal/README.md). |
| VRM MToon | A separate material specification. Blender features do not all transfer unchanged. Read back and compare the actual export. |

The [Lida model images in the shader README](https://github.com/Lida-V/LidaAngelToon#リダのモデルで見る3つの表示例) compare Blender development-reference materials with the Unity and UE implementations. The Blender column does not show application of the distributed add-on, and each engine column uses specially configured materials and images. They do not demonstrate identical appearance from defaults alone. Numeric equivalence between the add-on and common HLSL, unlisted operating systems/APIs/versions, and automatic VRM conversion are unverified or not included.

## The shortest Blender setup

1. Download the Blender add-on ZIP above and read [support scope](https://github.com/Lida-V/LidaAngelToon/blob/main/docs/SUPPORT.md) and [LICENSE](https://github.com/Lida-V/LidaAngelToon/blob/main/LICENSE).
2. In Blender, use Edit → Preferences → Add-ons → Install from Disk. Select the ZIP without extracting it, enable the add-on, and use EEVEE.
3. Add a sphere and open LidaAngelToon with `N` in the 3D View. Choose `Cloth` → `Apply to selected meshes`, then check color and shadow in rendered display before applying it to a model copy. Preserve original materials and images. Compare the whole body and required close-ups with the same light and camera.
4. If exporting, use [the read-back procedure](visual-handoff.md) to check how materials, AO, highlights, and outlines reproduce.

The target is the active material of selected meshes. Follow the shader repository's [installation and update instructions](https://github.com/Lida-V/LidaAngelToon/blob/main/docs/INSTALL.md) for setup, main-light selection, and restoring original materials. Displaying correctly in Blender does not guarantee the same appearance elsewhere.

You do not need to install the Skills, Blender material generator, Unity/UE implementations, and extra VRM features all at once. Choose your supported environment and prepare only its required dependencies. Neither reference dance FBX files nor avatar models are included in the shader pack.

## Starting in Unity or UE

For Unity, place `unity/com.github.lida-v.lidaangeltoon` from the ZIP with its `.meta` files, create URP materials, and set base colors and images. For UE, place `unreal/LidaAngelToon` under Content, enable the Python Editor Script Plugin, and build materials and related assets with the included script. Follow each installation document above for exact placement and requirements.

Check the main light, outlines, and colors on primitives first. Then assign materials to a model copy and compare full-body and close-up views. Check translucent overlap, outline normals, exposure and tone curves, and UE's cast-shadow limitation too. Supply your own model, images, and material assignment table; Blender settings do not transfer automatically.

For differences, use [appearance adjustment by destination](cross-engine-look.md). Check image import and color management, base color and shadow, hair highlights, then outlines and transparency. Separate shared-source corrections from engine-specific behavior.

## Pearl and aurora looks: LidaAuroraToon

[LidaAuroraToon](https://github.com/Lida-V/LidaAuroraToon) is a separate shader for Blender (EEVEE). On top of LidaAngelToon's soft two-step shading it adds nacre iridescence, aurora light that flows or waves like a curtain, translucency that grows where the surface is thin, and a glow on the outlines of hair locks. It has presets for shells, scales, fins, pearls, gems, and hair, and master sliders for strength, speed, and color.

- Its checked scope is rendering in Blender 5.3 / EEVEE. It does not support Cycles, VRM, Unity, or UE.
- An exported VRM uses MToon, and this look does not carry over. Restore the original materials on the export copy and build the destination look with [cross-engine look](cross-engine-look.md).
- The light bloom is a compositing effect; in another engine, rebuild it with that engine's bloom.
- Where a part's original material already has a transparency image, check the range of its values before stacking a preset's opacity on top (it becomes transparent twice).
- See the shader's README for usage, the list of inputs, and its LICENSE. No rights to the character images are granted.
- **Replace the glow colors for each character.** The colors of the hair outline glow and the aurora come from color ramps inside the node group (`GlintRamp`, `AuroraRamp`), and the defaults are one particular character's palette. For another character, replace the ramps in the Blend after applying the shader with colors taken from its outfit, eyes and accessories (the shader code is not changed). When the colors do not fit, do not escape by raising whiteness to wash them out. To spread the light, raising only the bloom strength blows it out to white, so give the bloom itself a color (`Tint` and `Saturation` of the Glare node). The hair can look a different color only in frames where an aurora band passes; then list the material inputs and lower the band strength for the shot only.

## Bundled illustration hard-cel toon builder (`lida_cel_toon.py`, optional)

When you want a crisp 2D illustration cel look in Blender—warm-shifted 2-band hard-cel shadows, stepped ribbon specular highlights on hair and props, sharp rim lighting, subtle AO crease darkening, and color-tinted inverted-hull ink outlines—use the bundled `lida_cel_toon.py` ([model tools](model-tools.md)). It automatically classifies material roles (`face`, `hair`, `cloth`, `prop`, `eye`, `eyelash`), outlines the face while excluding eyes, lashes, oral details and transparent layers, and writes a new `.blend` non-destructively (optional alongside `LidaAngelToon` and standard PBR).

## Updates and attribution

Record the version, presets, and your material changes, and update a recoverable copy. Check primitives → model comparisons under matching conditions → save and reopen. Do not reuse an old-version video as verification of a new version.

Models and ordinary rendered outputs require no credit. When including the shader in a public app or new Skills, follow [attribution](usage-and-attribution.md) and the shader's file-specific licenses. The Blender add-on using `bpy` is GPL-3.0-or-later. In 0.2.1, Unity, UE, common HLSL, documentation, and original assets use Lida Attribution License 1.1. Preserve `LICENSE.md` in the Unity package and UE folder; the shader repository's LICENSE governs the file-by-file mapping. This does not change the Skills' own terms.
