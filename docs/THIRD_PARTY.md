# Third-party assets of the web front-end

| Asset | Where | Licence | Credit |
| --- | --- | --- | --- |
| Car 3D model "Green Sedan Car" (glTF, unbranded generic four-door sedan) | `web/assets/car/Sedan.glb` | CC0 1.0 (public domain, no credit required) | Mint free 3D models, https://mint.gg/free-3d-models/green-sedan-car . Used unmodified; it replaces the former CC BY 4.0 "CarConcept" supercar, which is no longer shipped. |
| three.js r187 and its loaders | `web/vendor/three/` | MIT | three.js authors |
| GSAP 3.13.0 and ScrollTrigger | `web/vendor/gsap/` (notice: `LICENSE`) | GSAP standard "no charge" licence (https://gsap.com/standard-license) | GreenSock |
| Lenis 1.3.11 | `web/vendor/gsap/lenis.min.js` (licence: `LICENSE-lenis.txt`) | MIT | Darkroom Engineering |
| Geist fonts | `web/fonts/geist/` | SIL OFL 1.1 | Vercel |

All files are vendored: the page loads nothing from a network.

## Optional vision experiment (not part of the prototype)

| Asset | Where | Licence | Note |
| --- | --- | --- | --- |
| Ultralytics (YOLOv8) | `requirements-vision.txt`, optional install only | **AGPL-3.0** | Used only for an offline experiment; not imported by `src/vericlaim`, not shipped with the demo. Pretrained weights (`*.pt`) are downloaded locally and git-ignored. Distributing a product built on it would require AGPL compliance or an Ultralytics enterprise licence. |
| VehiDE dataset | `data/vehide/` (git-ignored) | Apache 2.0 (as stated on the Kaggle page) | Source: https://www.kaggle.com/datasets/hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection. Images are never committed. |
| PyTorch (CPU) | `requirements-vision.txt` instructions | BSD-3-Clause | Optional. |
