"""Lesson 1, Step 2: GEOMETRY -- where is the material?

OpenMC uses Constructive Solid Geometry (CSG), built in 4 layers:
  SURFACE  : an infinite mathematical shape, e.g. sphere x^2+y^2+z^2 = r^2
  REGION   : one side of a surface.  -s = inside (negative side), +s = outside
  CELL     : a region filled with a material
  GEOMETRY : the collection of all cells (the "universe")
Every point in space must belong to exactly one cell, otherwise neutrons get lost.
"""
import openmc
from step1_materials import heu, materials

# SURFACE: sphere centred at the origin, radius in cm.
# boundary_type="vacuum": a neutron crossing it is killed = LEAKAGE.
sphere = openmc.Sphere(surface_id=1, r=8.7407, boundary_type="vacuum")

# REGION: -sphere means "inside the sphere"
inside = -sphere

# CELL: inside of the sphere, filled with HEU
core = openmc.Cell(cell_id=1, name="HEU core", fill=heu, region=inside)

# GEOMETRY: just one cell. Outside the vacuum boundary nothing is tracked.
geometry = openmc.Geometry([core])

if __name__ == "__main__":
    geometry.export_to_xml()   # writes geometry.xml
    print(core)

    # A slice plot through the centre (xy plane), coloured by material.
    # This is how you check you built what you think you built.
    plot = openmc.SlicePlot()          # (older OpenMC versions: openmc.Plot())
    plot.basis = "xy"
    plot.width = (20.0, 20.0)      # cm
    plot.pixels = (400, 400)
    plot.color_by = "material"
    plot.filename = "geometry_xy"
    openmc.Plots([plot]).export_to_xml()
    materials.export_to_xml()
    openmc.plot_geometry(output=True)   # runs `openmc --plot`, writes geometry_xy.png
