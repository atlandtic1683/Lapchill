# Lapchill G14 Cooling Stand CAD Package

Parametric CadQuery mechanical CAD package for the Lapchill high-airflow cooling stand, engineered specifically for the **2024 ASUS ROG Zephyrus G14 GA403UU** (311 x 220 x 16 mm chassis).

- **Live Website:** [lapchill.online](https://lapchill.online)
- **CAD Package (Google Drive):** [Download STEP, STL, and Print Guide](https://drive.google.com/drive/folders/1Q3zoeRANHyCbQWEvpKJd9nNmhroWrJSu?usp=sharing)
- **Raw Thermal Telemetry (Google Drive):** [Download Raw CSV Data](https://drive.google.com/drive/folders/1k_oiUY66iREU6DK6ReUEDUDWwPR5uKsh?usp=sharing)

## Package Structure

- `Wood assembled as is/`
  - Phase 1 digital twin of the physical recycled table-leg and 7.5 mm floorboard prototype.
  - Includes individual `.step` and `.stl` parts, `lapchill_as_built_assembly.step`, `lapchill_as_built_assembly.stl`, `lapchill_fit_check_assembly.step` (with dual 80 mm fan and G14 reference blocks), and `cut_list.csv`.
- `3D print/`
  - Phase 2 modular, support-free FDM 3D-printable redesign split into 8 interlocking parts that fit on any standard 220 x 220 mm build plate (`<= 215 x 215 x 200 mm`).
  - Includes individual pre-oriented `.stl` and `.step` files, `lapchill_3d_print_full_assembly.step`, `lapchill_3d_print_full_assembly.stl`, and `PRINT_GUIDE.md` with complete slicer settings and M4 hardware BOM.
- `LICENSE.txt`
  - CERN Open Hardware Licence Version 2 - Permissive (CERN-OHL-P v2).

## Locked Functional Dimensions

| Specification | Value |
| :---- | :---- |
| Finished Frame Envelope (W x D x H) | 315.0 x 275.0 x 90.0 mm |
| Rear Laptop Retention Lip | 5.0 mm integrated rise |
| Fan Mounting Deck | 315.0 x 133.0 x 7.5 mm (top face at Z = 45.0 mm) |
| Air-Separation Baffle | 225.0 x 7.5 x 90.0 mm seated at Y = 222.5 to 230.0 mm |
| Fan Cutouts | 76.0 mm circular bores + 71.5 x 71.5 mm pattern of 4.4 mm M4 holes |
| Target Hardware | 2024 ASUS ROG Zephyrus G14 GA403UU (311 x 220 x 16 mm) |

## Thermal Architecture

The stand elevates the laptop 90 mm above the desk surface and uses a full-height vertical air-separation baffle directly beneath the rear hinge exhaust zone (`Y = 222.5 to 230.0 mm`). This prevents hot exhaust air from recirculating into the dual 80 mm high-static-pressure intake fans (`Y = 160.0 mm`) feeding cool ambient air directly into the G14 bottom intake vents.

## License

Released under the **CERN Open Hardware Licence Version 2 - Permissive (CERN-OHL-P v2)**. See `LICENSE.txt` for details.
