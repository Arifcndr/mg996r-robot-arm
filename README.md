# MG996R Robot Arm

A four-axis desktop arm with a parallel gripper. Four MG996R servos move the base, shoulder, elbow and wrist. A separate SG90 opens and closes the jaws.

[Assembly model](MG996R_4_Eksen.step) · [Printable parts](STL/) · [Print quantities](Baski_adetleri.txt) · [Türkçe montaj kılavuzu](01_Baski_ve_Montaj.html)

![Four-axis arm with servo mounts and articulated gripper](02_Robot_Kol.png)

> **Prototype status**
> Physical assembly, payload and repeatability have yet to be tested. Start with the fit gauge before printing the full set. This repository covers mechanical design only.

## Build the arm

1. Download the repository as a ZIP and extract it. Open **01_Baski_ve_Montaj.html** locally for the illustrated Turkish assembly guide, hardware list and printing instructions.
2. Print the [servo fit gauge](ON_TEST/00_MG996R_disk_mastar.stl) at 100% scale. Check its **91 × 29 × 5 mm** dimensions and test the servo body, mounting holes and horn against your hardware.
3. Follow the [print list](Baski_adetleri.txt). The 22 unique designs require 33 prints including four optional covers (parts 16 and 17). The gauge is separate.

| Mechanical detail | Specification |
| --- | --- |
| Upper arm / forearm | 110 mm / 100 mm |
| Shoulder axis above base | 123 mm |
| Servo horn | 20 mm disc, four M3 tapped holes on a 14 mm bolt circle |
| Model units | Millimetres |

## Inspect or modify the design

![Parallel gripper and gear mechanism](03_Kiskac.png)

| Format | Entry point |
| --- | --- |
| Complete neutral assembly | [MG996R_4_Eksen.step](MG996R_4_Eksen.step) |
| Individual solids | [STEP](STEP/) |
| Native assembly | [SOLIDWORKS](SOLIDWORKS/MG996R_4_Eksen.SLDASM) — keep the adjacent part files together |
| Parametric geometry | [Kaynak/robot.py](Kaynak/robot.py) |

### Regenerate the CAD files

Use Python 3.12 in a virtual environment. From the repository root on Windows, run the following commands.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe Kaynak/robot.py
.\.venv\Scripts\python.exe Kaynak/robot.py check sweep
~~~

The generator writes to **Kaynak/Yeni_cikti/**. Reimport edited solids and verify mates separately in SOLIDWORKS. The sweep reports intersections at selected poses and does not cover the entire workspace.

### Check the published meshes

Run **python verify.py** with Python 3.12. It checks the print list, matching STEP filenames, binary STL structure and edge counts for all 22 parts and the fit gauge. No CAD packages are needed for this check.
