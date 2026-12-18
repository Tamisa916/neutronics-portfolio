"""Lesson 1, Step 2c: visualize the geometry.

1. geometry_annotated.png: 2D slice with surface / regions / cell / boundary labelled
2. geometry_3d.png: 3D ray-traced picture of the sphere (openmc.SolidRayTracePlot)
"""
import matplotlib.pyplot as plt
import openmc
from step1_materials import heu, materials
from step2_geometry import geometry, sphere, core

R = sphere.r

# ---- 1. annotated 2D slice ------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(11, 5.2))
for ax, basis in zip(axes, ["xy", "xz"]):
    geometry.plot(basis=basis, width=(24, 24), pixels=(400, 400),
                  color_by="material", colors={heu: "goldenrod"}, axes=ax)
    ax.add_patch(plt.Circle((0, 0), R, fill=False, color="black", lw=2))
    ax.set_title(f"{basis} slice through the centre")
axes[0].annotate("", xy=(R, 0), xytext=(0, 0),
                 arrowprops=dict(arrowstyle="->", lw=1.5))
axes[0].text(R / 2, 0.6, f"r = {R} cm", ha="center")
axes[0].text(0, -3, "REGION  -1  (inside)\nCELL 1 = HEU", ha="center",
             fontsize=10, weight="bold")
axes[0].text(-11.5, 10.5, "REGION  +1  (outside)\nno cell: not modelled",
             fontsize=9, va="top")
axes[0].annotate("SURFACE 1: sphere\nboundary = vacuum\n(neutron crossing it = leaked)",
                 xy=(R * 0.707, -R * 0.707), xytext=(2, -11.5), fontsize=9,
                 arrowprops=dict(arrowstyle="->"))
axes[1].text(0, 0, "same sphere seen\nfrom the side:\nit's 3D", ha="center",
             va="center", fontsize=10)
fig.suptitle("Godiva geometry: surface → region → cell")
fig.tight_layout()
fig.savefig("geometry_annotated.png", dpi=150)

# ---- 2. 3D ray-traced render ---------------------------------------------
rt = openmc.SolidRayTracePlot()
rt.pixels = (500, 500)
rt.camera_position = (16.0, -13.0, 10.0)   # cm, where the "camera" sits
rt.look_at = (0.0, 0.0, 0.0)
rt.light_position = (30.0, -40.0, 40.0)
rt.color_by = "material"
rt.colors = {heu: "goldenrod"}
rt.opaque_domains = [heu]
rt.filename = "geometry_3d"
openmc.Plots([rt]).export_to_xml()
geometry.export_to_xml()
materials.export_to_xml()
openmc.plot_geometry(output=False)
print("wrote geometry_annotated.png and geometry_3d.png")
