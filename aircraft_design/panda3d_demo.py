"""Fly the AeroSandbox general-aviation aircraft interactively in a synthetic Panda3D world."""

import math
import sys
from dataclasses import dataclass
from pathlib import Path
import aerosandbox as asb
import numpy as np
from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from panda3d.core import (
    AmbientLight,
    DirectionalLight,
    Filename,
    Fog,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    Material,
    NodePath,
    PNMImage,
    TextNode,
    Texture,
    TransparencyAttrib,
    Vec3,
    Vec4,
    loadPrcFileData,
)
import aerosandbox_demo as design

# Set the window size and title before Panda3D starts.
loadPrcFileData("", "win-size 1280 720")
loadPrcFileData("", "window-title AeroSandbox Flight Simulator")

# Fix the physics step and the number of catch-up steps allowed per frame.
PHYSICS_STEP = 1.0 / 240.0
MAX_PHYSICS_STEPS = 10
# Limit the thrust to a useful multiple of the trimmed cruise thrust.
THRUST_SCALE = 2.5
# Start south of the runway at the trimmed cruise altitude.
START_NORTH = -1500.0
START_EAST = 0.0
START_ALTITUDE = 500.0
# Set the control travels used by the interactive controls.
MAX_ELEVATOR = 12.0
MAX_AILERON = 10.0
MAX_RUDDER = 12.0
# Smooth the stick inputs so that keyboard taps do not step the controls.
CONTROL_SMOOTHING = 5.0
THROTTLE_RATE = 0.35
# Name the camera modes in cycle order.
CAMERA_MODES = ("Chase", "Cockpit", "Wing")
# Use a fixed seed so the synthetic scenery is identical on every run.
SCENERY_SEED = 20260408
# Cache materials by name and colour.
_MATERIALS: dict[tuple[str, tuple[float, float, float]], Material] = {}


def make_material(name: str, colour: tuple[float, float, float]) -> Material:
    """Return a lit material with the given diffuse colour."""
    # Reuse a cached material when the same colour is requested again.
    key = (name, tuple(colour))
    if key in _MATERIALS:
        return _MATERIALS[key]
    # Build a diffuse material with a soft ambient and specular response.
    material = Material(name)
    material.setDiffuse(Vec4(*colour, 1.0))
    material.setAmbient(Vec4(*(0.55 * component for component in colour), 1.0))
    material.setSpecular(Vec4(0.22, 0.22, 0.22, 1.0))
    material.setShininess(16.0)
    _MATERIALS[key] = material

    return material


def face_normal(vertices: list[np.ndarray]) -> np.ndarray:
    """Return the unit normal of a polygon using Newell's method."""
    # Accumulate the area-weighted normal around the polygon.
    normal = np.zeros(3)
    for index, first in enumerate(vertices):
        second = vertices[(index + 1) % len(vertices)]
        normal[0] += (first[1] - second[1]) * (first[2] + second[2])
        normal[1] += (first[2] - second[2]) * (first[0] + second[0])
        normal[2] += (first[0] - second[0]) * (first[1] + second[1])
    # Guard against degenerate faces.
    length = float(np.linalg.norm(normal))
    if length < 1e-12:
        return np.array([0.0, 0.0, 1.0])

    return normal / length


def orient_face(vertices: list[np.ndarray], reference: np.ndarray) -> list[np.ndarray]:
    """Return the face wound so that its normal points away from a reference point."""
    # Reverse the winding when the face normal points towards the reference.
    centre = np.mean(np.vstack(vertices), axis=0)
    if float(np.dot(face_normal(vertices), centre - reference)) < 0.0:
        return list(reversed(vertices))

    return vertices


def build_geom_node(
    name: str,
    faces: list[list[np.ndarray]],
    material: Material,
) -> NodePath:
    """Build a flat-shaded GeomNode from a list of polygon faces."""
    # Count the duplicated vertices needed for flat shading.
    vertex_count = sum(len(face) for face in faces if len(face) >= 3)
    data = GeomVertexData(name, GeomVertexFormat.getV3n3(), Geom.UHStatic)
    data.setNumRows(vertex_count)
    vertex_writer = GeomVertexWriter(data, "vertex")
    normal_writer = GeomVertexWriter(data, "normal")
    triangles = GeomTriangles(Geom.UHStatic)
    row = 0
    # Write one normal per face and triangulate the polygon as a fan.
    for face in faces:
        if len(face) < 3:
            continue
        normal = face_normal(face)
        base = row
        for point in face:
            vertex_writer.addData3(float(point[0]), float(point[1]), float(point[2]))
            normal_writer.addData3(float(normal[0]), float(normal[1]), float(normal[2]))
            row += 1
        for index in range(1, len(face) - 1):
            triangles.addVertices(base, base + index, base + index + 1)
    triangles.closePrimitive()
    # Assemble the geometry and give it a lit material.
    geometry = Geom(data)
    geometry.addPrimitive(triangles)
    node = GeomNode(name)
    node.addGeom(geometry)
    path = NodePath(node)
    path.setMaterial(material)
    path.setTwoSided(True)

    return path


def build_textured_quad(
    name: str,
    width: float,
    height: float,
    texture: Texture,
    repeats: float,
    colour: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> NodePath:
    """Build a horizontal quad with a repeating texture."""
    # Define the four corners with texture coordinates.
    corners = (
        (-width / 2.0, -height / 2.0, 0.0, repeats),
        (width / 2.0, -height / 2.0, repeats, repeats),
        (width / 2.0, height / 2.0, repeats, 0.0),
        (-width / 2.0, height / 2.0, 0.0, 0.0),
    )
    data = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UHStatic)
    data.setNumRows(4)
    vertex_writer = GeomVertexWriter(data, "vertex")
    normal_writer = GeomVertexWriter(data, "normal")
    texture_writer = GeomVertexWriter(data, "texcoord")
    for x, y, u, v in corners:
        vertex_writer.addData3(x, y, 0.0)
        normal_writer.addData3(0.0, 0.0, 1.0)
        texture_writer.addData2(u, v)
    triangles = GeomTriangles(Geom.UHStatic)
    triangles.addVertices(0, 1, 2)
    triangles.addVertices(0, 2, 3)
    triangles.closePrimitive()
    geometry = Geom(data)
    geometry.addPrimitive(triangles)
    node = GeomNode(name)
    node.addGeom(geometry)
    path = NodePath(node)
    path.setTexture(texture)
    path.setMaterial(make_material(f"{name}-material", colour))

    return path


def build_cloud_quad(
    name: str,
    width: float,
    height: float,
    texture: Texture,
) -> NodePath:
    """Build a vertical cloud quad that can be aimed at the camera."""
    # Define the four corners in the local x-z plane, facing along +y.
    corners = (
        (-width / 2.0, 0.0, -height / 2.0, 0.0, 1.0),
        (width / 2.0, 0.0, -height / 2.0, 1.0, 1.0),
        (width / 2.0, 0.0, height / 2.0, 1.0, 0.0),
        (-width / 2.0, 0.0, height / 2.0, 0.0, 0.0),
    )
    data = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UHStatic)
    data.setNumRows(4)
    vertex_writer = GeomVertexWriter(data, "vertex")
    normal_writer = GeomVertexWriter(data, "normal")
    texture_writer = GeomVertexWriter(data, "texcoord")
    for x, y, z, u, v in corners:
        vertex_writer.addData3(x, y, z)
        normal_writer.addData3(0.0, 1.0, 0.0)
        texture_writer.addData2(u, v)
    triangles = GeomTriangles(Geom.UHStatic)
    triangles.addVertices(0, 2, 1)
    triangles.addVertices(0, 3, 2)
    triangles.closePrimitive()
    geometry = Geom(data)
    geometry.addPrimitive(triangles)
    node = GeomNode(name)
    node.addGeom(geometry)
    path = NodePath(node)
    path.setTexture(texture)
    path.setMaterial(make_material(f"{name}-material", (1.0, 1.0, 1.0)))
    path.setTwoSided(True)

    return path


def add_flat_quad(
    faces: list[list[np.ndarray]],
    centre_x: float,
    centre_y: float,
    width: float,
    length: float,
    height: float,
) -> None:
    """Append a horizontal rectangle to a face list."""
    # Build the rectangle in the ground plane at the requested height.
    x0 = centre_x - width / 2.0
    x1 = centre_x + width / 2.0
    y0 = centre_y - length / 2.0
    y1 = centre_y + length / 2.0
    faces.append(
        [
            np.array([x0, y0, height]),
            np.array([x1, y0, height]),
            np.array([x1, y1, height]),
            np.array([x0, y1, height]),
        ]
    )


def add_box(
    faces: list[list[np.ndarray]],
    centre: tuple[float, float, float],
    size: tuple[float, float, float],
) -> None:
    """Append a closed axis-aligned box to a face list."""
    # Unpack the centre and the side lengths.
    centre_x, centre_y, centre_z = centre
    size_x, size_y, size_z = size
    x0, x1 = centre_x - size_x / 2.0, centre_x + size_x / 2.0
    y0, y1 = centre_y - size_y / 2.0, centre_y + size_y / 2.0
    z0, z1 = centre_z - size_z / 2.0, centre_z + size_z / 2.0
    reference = np.array(centre)
    # Add the six faces and orient them away from the box centre.
    for corners in (
        [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)],
        [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
        [(x0, y0, z0), (x0, y0, z1), (x1, y0, z1), (x1, y0, z0)],
        [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
        [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
        [(x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)],
    ):
        face = [np.array(point, dtype=float) for point in corners]
        faces.append(orient_face(face, reference))


def add_cone(
    faces: list[list[np.ndarray]],
    base_centre: tuple[float, float, float],
    radius: float,
    height: float,
    segments: int,
    cap: bool = True,
) -> None:
    """Append an upward-pointing cone to a face list."""
    # Build the base ring and the apex.
    centre_x, centre_y, base_z = base_centre
    ring = [
        np.array(
            [
                centre_x + radius * math.cos(2.0 * math.pi * index / segments),
                centre_y + radius * math.sin(2.0 * math.pi * index / segments),
                base_z,
            ]
        )
        for index in range(segments)
    ]
    apex = np.array([centre_x, centre_y, base_z + height])
    reference = np.array([centre_x, centre_y, base_z + height / 3.0])
    # Connect every base edge to the apex.
    for index in range(segments):
        face = [ring[index], ring[(index + 1) % segments], apex]
        faces.append(orient_face(face, reference))
    # Optionally close the base with a downward-facing fan.
    if cap:
        base_centre_point = np.array([centre_x, centre_y, base_z])
        base_reference = np.array([centre_x, centre_y, base_z - height])
        for index in range(segments):
            face = [
                base_centre_point,
                ring[(index + 1) % segments],
                ring[index],
            ]
            faces.append(orient_face(face, base_reference))


def add_cylinder_x(
    faces: list[list[np.ndarray]],
    centre: tuple[float, float, float],
    radius: float,
    length: float,
    segments: int,
) -> None:
    """Append a closed cylinder whose axis runs along world x."""
    # Build two rings around the x axis.
    centre_x, centre_y, centre_z = centre
    ring_a = []
    ring_b = []
    for index in range(segments):
        angle = 2.0 * math.pi * index / segments
        ring_a.append(
            np.array(
                [
                    centre_x - length / 2.0,
                    centre_y + radius * math.cos(angle),
                    centre_z + radius * math.sin(angle),
                ]
            )
        )
        ring_b.append(
            np.array(
                [
                    centre_x + length / 2.0,
                    centre_y + radius * math.cos(angle),
                    centre_z + radius * math.sin(angle),
                ]
            )
        )
    reference = np.array(centre)
    # Connect the rings and close both ends.
    for index in range(segments):
        next_index = (index + 1) % segments
        face = [ring_a[index], ring_a[next_index], ring_b[next_index], ring_b[index]]
        faces.append(orient_face(face, reference))
    for ring, end_reference in (
        (ring_a, reference + np.array([-length, 0.0, 0.0])),
        (ring_b, reference + np.array([length, 0.0, 0.0])),
    ):
        centre_point = np.mean(np.vstack(ring), axis=0)
        for index in range(segments):
            face = [
                centre_point,
                ring[index],
                ring[(index + 1) % segments],
            ]
            faces.append(orient_face(face, end_reference))


def add_cone_y(
    faces: list[list[np.ndarray]],
    base_centre: tuple[float, float, float],
    radius: float,
    length: float,
    segments: int,
) -> None:
    """Append a cone whose axis runs along world y."""
    # Build the base ring and the forward apex.
    centre_x, centre_y, centre_z = base_centre
    ring = [
        np.array(
            [
                centre_x + radius * math.cos(2.0 * math.pi * index / segments),
                centre_y,
                centre_z + radius * math.sin(2.0 * math.pi * index / segments),
            ]
        )
        for index in range(segments)
    ]
    apex = np.array([centre_x, centre_y + length, centre_z])
    reference = np.array([centre_x, centre_y + length / 3.0, centre_z])
    for index in range(segments):
        face = [ring[index], ring[(index + 1) % segments], apex]
        faces.append(orient_face(face, reference))
    # Close the rear of the cone.
    base_point = np.array([centre_x, centre_y, centre_z])
    base_reference = np.array([centre_x, centre_y - length, centre_z])
    for index in range(segments):
        face = [base_point, ring[(index + 1) % segments], ring[index]]
        faces.append(orient_face(face, base_reference))


def geometry_to_local(point: np.ndarray, centre: np.ndarray) -> np.ndarray:
    """Convert a geometry-axes point to the aircraft-local right-forward-up frame."""
    return np.array(
        [
            point[1] - centre[1],
            -(point[0] - centre[0]),
            point[2] - centre[2],
        ]
    )


def sample_section(
    wing: asb.Wing,
    index: int,
    mirror: int,
    count: int,
) -> tuple[list[np.ndarray], np.ndarray]:
    """Sample one wing cross-section in geometry axes and return its chordwise coordinates."""
    # Resample the closed aerofoil contour to a manageable number of points.
    coordinates = np.asarray(wing.xsecs[index].airfoil.coordinates, dtype=float)
    indices = np.linspace(0, len(coordinates) - 1, count).astype(int)
    sampled = coordinates[indices]
    points = []
    for chord_fraction, thickness_fraction in sampled:
        # Use AeroSandbox's own section frame so that twisted and vertically
        # mounted surfaces get the correct chord and thickness directions.
        point = np.asarray(
            wing.mesh_line(
                x_nondim=float(chord_fraction),
                z_nondim=float(thickness_fraction),
                add_camber=False,
            )[index],
            dtype=float,
        )
        point[1] *= mirror
        points.append(point)

    return points, sampled


def wing_faces(
    wing: asb.Wing,
    mirror: int,
    count: int,
) -> list[list[np.ndarray]]:
    """Build the faces of one half-wing in geometry axes."""
    # Sample every span station.
    sections = [
        sample_section(wing, index, mirror, count)[0]
        for index in range(len(wing.xsecs))
    ]
    faces = []
    # Skin the wing between adjacent stations.
    for station in range(len(sections) - 1):
        first = sections[station]
        second = sections[station + 1]
        reference = np.mean(np.vstack([first, second]), axis=0)
        for index in range(len(first)):
            next_index = (index + 1) % len(first)
            face = [
                first[index],
                first[next_index],
                second[next_index],
                second[index],
            ]
            faces.append(orient_face(face, reference))
    # Close the outboard tip with a fan from the section centre.
    tip = sections[-1]
    tip_centre = np.mean(np.vstack(tip), axis=0)
    if len(sections) > 1:
        span_direction = tip_centre - np.mean(np.vstack(sections[-2]), axis=0)
    else:
        span_direction = np.array([0.0, float(mirror), 0.0])
    outward = tip_centre + span_direction
    for index in range(len(tip)):
        face = [tip_centre, tip[index], tip[(index + 1) % len(tip)]]
        faces.append(orient_face(face, outward))

    return faces


def resample_loop(loop: list[np.ndarray], count: int) -> list[np.ndarray]:
    """Resample a closed polygon to a fixed number of points by arc length."""
    # Guard against degenerate outlines.
    if len(loop) < 2:
        return list(loop)
    points = np.vstack(loop)
    closed = np.vstack([points, points[0]])
    lengths = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    cumulative = np.concatenate([[0.0], np.cumsum(lengths)])
    total = float(cumulative[-1])
    if total < 1e-9:
        return list(loop)
    # Interpolate the requested number of evenly spaced points around the loop.
    result = []
    for target in np.linspace(0.0, total, count, endpoint=False):
        segment = min(
            int(np.searchsorted(cumulative, target, side="right")) - 1,
            len(points) - 1,
        )
        fraction = (target - cumulative[segment]) / max(lengths[segment], 1e-12)
        result.append(
            closed[segment] + fraction * (closed[segment + 1] - closed[segment])
        )

    return result


def control_surface_loop(
    wing: asb.Wing,
    index: int,
    hinge_fraction: float,
    mirror: int,
    count: int,
) -> tuple[list[np.ndarray], np.ndarray]:
    """Return the closed outline of a trailing-edge control surface and its hinge centre."""
    # Sample the section and retain the part aft of the hinge.
    points, sampled = sample_section(wing, index, mirror, count)
    aft = sampled[:, 0] >= hinge_fraction
    # The contour runs from the upper trailing edge around the nose to the lower
    # trailing edge, so splitting at mid-chord separates the two surfaces.
    upper = []
    lower = []
    for sample_index in range(len(aft)):
        if not aft[sample_index]:
            continue
        if sample_index <= len(aft) // 2:
            upper.append(points[sample_index])
        else:
            lower.append(points[sample_index])
    if len(upper) < 2 or len(lower) < 2:
        return [], np.zeros(3)
    loop = upper + lower
    # Locate the hinge on the camber line at the requested chord fraction.
    hinge = np.asarray(
        wing.mesh_line(
            x_nondim=float(hinge_fraction),
            z_nondim=0.0,
            add_camber=True,
        )[index],
        dtype=float,
    )
    hinge[1] *= mirror

    return loop, hinge


class AircraftVisual:
    """Build and animate a low-poly visual model of the AeroSandbox aircraft."""

    def __init__(
        self,
        parent: NodePath,
        aircraft: asb.Airplane,
        mass_props: asb.MassProperties,
    ) -> None:
        """Create the visual model under the supplied parent node."""
        # Store the centre of gravity used for the geometry-to-local conversion.
        self.centre = np.array(
            [mass_props.x_cg, mass_props.y_cg, mass_props.z_cg],
            dtype=float,
        )
        # Create the aircraft root at the centre of gravity.
        self.node = parent.attachNewNode("aircraft")
        self.control_nodes: dict[tuple[str, int], tuple[NodePath, str]] = {}
        # Build every visible component.
        self._build_fuselage(aircraft.fuselages[0])
        for wing in aircraft.wings:
            self._build_wing(wing)
        self._build_propeller()
        self._build_landing_gear()
        self.propeller_angle = 0.0

    def _build_fuselage(self, fuselage: asb.Fuselage) -> None:
        """Build the fuselage shell, canopy and tail cone."""
        # Build rings of elliptic cross-sections along the fuselage.
        segments = 20
        rings = []
        for xsec in fuselage.xsecs:
            centre = np.asarray(xsec.xyz_c, dtype=float)
            ring = [
                np.array(
                    [
                        centre[0],
                        centre[1]
                        + 0.5 * xsec.width * math.cos(2.0 * math.pi * index / segments),
                        centre[2]
                        + 0.5
                        * xsec.height
                        * math.sin(2.0 * math.pi * index / segments),
                    ]
                )
                for index in range(segments)
            ]
            rings.append((centre, ring))
        faces = []
        # Skin the fuselage between adjacent rings.
        for station in range(len(rings) - 1):
            _, first = rings[station]
            _, second = rings[station + 1]
            reference = np.mean(np.vstack([first, second]), axis=0)
            for index in range(segments):
                next_index = (index + 1) % segments
                face = [
                    first[index],
                    first[next_index],
                    second[next_index],
                    second[index],
                ]
                faces.append(orient_face(face, reference))
        # Close the nose and the tail with fans.
        for ring, centre, direction in (
            (rings[0][1], rings[0][0], np.array([-1.0, 0.0, 0.0])),
            (rings[-1][1], rings[-1][0], np.array([1.0, 0.0, 0.0])),
        ):
            reference = centre + direction
            for index in range(segments):
                face = [
                    centre,
                    ring[(index + 1) % segments],
                    ring[index],
                ]
                faces.append(orient_face(face, reference))
        # Convert to the aircraft-local frame and attach the shell.
        local_faces = [
            [geometry_to_local(point, self.centre) for point in face] for face in faces
        ]
        shell = build_geom_node(
            "fuselage",
            local_faces,
            make_material("fuselage", (0.81, 0.82, 0.83)),
        )
        shell.reparentTo(self.node)
        # Add a dark canopy above the cabin.
        self._build_ellipsoid(
            "canopy",
            (1.90, 0.0, 0.70),
            (0.95, 0.52, 0.30),
            (0.10, 0.17, 0.24),
        )
        # Add a dark cowling ring at the nose.
        self._build_ellipsoid(
            "cowling",
            (0.45, 0.0, 0.0),
            (0.20, 0.34, 0.33),
            (0.26, 0.27, 0.29),
        )

    def _build_ellipsoid(
        self,
        name: str,
        centre: tuple[float, float, float],
        radii: tuple[float, float, float],
        colour: tuple[float, float, float],
    ) -> None:
        """Build a low-poly ellipsoid in geometry axes."""
        # Use a latitude-longitude grid.
        latitude_steps = 6
        longitude_steps = 12
        points = []
        for latitude in range(latitude_steps + 1):
            angle = math.pi * latitude / latitude_steps
            for longitude in range(longitude_steps):
                azimuth = 2.0 * math.pi * longitude / longitude_steps
                points.append(
                    np.array(
                        [
                            centre[0] + radii[0] * math.sin(angle) * math.cos(azimuth),
                            centre[1] + radii[1] * math.sin(angle) * math.sin(azimuth),
                            centre[2] + radii[2] * math.cos(angle),
                        ]
                    )
                )
        faces = []
        reference = np.array(centre)
        for latitude in range(latitude_steps):
            for longitude in range(longitude_steps):
                next_longitude = (longitude + 1) % longitude_steps
                first = latitude * longitude_steps + longitude
                second = latitude * longitude_steps + next_longitude
                third = (latitude + 1) * longitude_steps + next_longitude
                fourth = (latitude + 1) * longitude_steps + longitude
                face = [points[first], points[second], points[third], points[fourth]]
                faces.append(orient_face(face, reference))
        local_faces = [
            [geometry_to_local(point, self.centre) for point in face] for face in faces
        ]
        ellipsoid = build_geom_node(name, local_faces, make_material(name, colour))
        ellipsoid.reparentTo(self.node)

    def _build_wing(self, wing: asb.Wing) -> None:
        """Build a wing, its tip, and any control surfaces."""
        # Build the right half of a symmetric wing and mirror it to the left.
        mirrors = (1, -1) if wing.symmetric else (1,)
        for mirror in mirrors:
            faces = wing_faces(wing, mirror, 41)
            local_faces = [
                [geometry_to_local(point, self.centre) for point in face]
                for face in faces
            ]
            colour = (0.88, 0.89, 0.90)
            surface = build_geom_node(
                f"{wing.name}-{mirror}",
                local_faces,
                make_material(f"{wing.name}-{mirror}", colour),
            )
            surface.reparentTo(self.node)
            # Add the control surfaces defined on each span station.
            for station, xsec in enumerate(wing.xsecs):
                if not xsec.control_surfaces:
                    continue
                # Select the neighbouring station that completes the panel.
                neighbour = (
                    station + 1 if station + 1 < len(wing.xsecs) else station - 1
                )
                if neighbour < 0:
                    continue
                for control in xsec.control_surfaces:
                    self._build_control_surface(
                        wing,
                        station,
                        neighbour,
                        control,
                        mirror,
                    )

    def _build_control_surface(
        self,
        wing: asb.Wing,
        first_index: int,
        second_index: int,
        control: asb.ControlSurface,
        mirror: int,
    ) -> None:
        """Build one hinged control surface and register its animation node."""
        # Build the closed outline at both ends of the panel.
        loop_a, hinge_a = control_surface_loop(
            wing,
            first_index,
            control.hinge_point,
            mirror,
            81,
        )
        loop_b, hinge_b = control_surface_loop(
            wing,
            second_index,
            control.hinge_point,
            mirror,
            81,
        )
        if len(loop_a) < 4 or len(loop_b) < 4:
            return
        # Resample both outlines so that their vertices correspond exactly.
        loop_count = max(len(loop_a), len(loop_b))
        loop_a = resample_loop(loop_a, loop_count)
        loop_b = resample_loop(loop_b, loop_count)
        # Extrude the outline between the two stations.
        faces = []
        reference = np.mean(np.vstack(loop_a + loop_b), axis=0)
        for index in range(loop_count):
            next_index = (index + 1) % loop_count
            face = [
                loop_a[index],
                loop_a[next_index],
                loop_b[next_index],
                loop_b[index],
            ]
            faces.append(orient_face(face, reference))
        # Close both ends with fans from the centre of each outline.
        for loop, hinge, direction in (
            (loop_a, hinge_a, -mirror),
            (loop_b, hinge_b, mirror),
        ):
            centre = np.mean(np.vstack(loop), axis=0)
            outward = centre + np.array([0.0, float(direction), 0.0])
            for index in range(loop_count):
                face = [
                    centre,
                    loop[index],
                    loop[(index + 1) % loop_count],
                ]
                faces.append(orient_face(face, outward))
        # Place the pivot on the mid-span hinge line.
        pivot = 0.5 * (hinge_a + hinge_b)
        pivot_local = geometry_to_local(pivot, self.centre)
        local_faces = [
            [geometry_to_local(point, self.centre) - pivot_local for point in face]
            for face in faces
        ]
        # Select the material and the hinge axis for this kind of surface.
        if control.name.lower() == "rudder":
            colour = (0.78, 0.80, 0.83)
            axis = "heading"
        elif control.name.lower() == "aileron":
            colour = (0.72, 0.75, 0.80)
            axis = "pitch"
        else:
            colour = (0.80, 0.82, 0.85)
            axis = "pitch"
        node = build_geom_node(
            f"{control.name}-{mirror}",
            local_faces,
            make_material(f"{control.name}-{mirror}", colour),
        )
        node.reparentTo(self.node)
        node.setPos(Vec3(*pivot_local))
        self.control_nodes[(control.name, mirror)] = (node, axis)

    def _build_propeller(self) -> None:
        """Build the spinning propeller and its spinner."""
        # Locate the propeller at the nose in aircraft-local coordinates.
        hub = geometry_to_local(np.array([0.12, 0.0, 0.0]), self.centre)
        self.propeller = self.node.attachNewNode("propeller")
        self.propeller.setPos(Vec3(*hub))
        # Build two flat blades in the local right-up plane.
        faces = []
        for direction in (1.0, -1.0):
            add_box(
                faces,
                (0.0, 0.0, direction * 0.42),
                (0.075, 0.028, 0.78),
            )
        blades = build_geom_node(
            "propeller-blades",
            faces,
            make_material("propeller-blades", (0.10, 0.10, 0.11)),
        )
        blades.reparentTo(self.propeller)
        # Add a forward-pointing spinner cone.
        spinner_faces = []
        add_cone_y(spinner_faces, (0.0, 0.03, 0.0), 0.19, 0.46, 12)
        spinner = build_geom_node(
            "spinner",
            spinner_faces,
            make_material("spinner", (0.58, 0.60, 0.63)),
        )
        spinner.reparentTo(self.propeller)

    def _build_landing_gear(self) -> None:
        """Build a simple fixed tricycle undercarriage."""
        # Build the struts as thin boxes in aircraft-local coordinates.
        strut_faces = []
        wheel_faces = []
        for x_geometry, y_geometry, z_top, z_bottom, wheel_radius in (
            (0.82, 0.0, -0.42, -0.92, 0.22),
            (2.30, 1.18, -0.38, -0.98, 0.30),
            (2.30, -1.18, -0.38, -0.98, 0.30),
        ):
            top = geometry_to_local(
                np.array([x_geometry, y_geometry, z_top]), self.centre
            )
            bottom = geometry_to_local(
                np.array([x_geometry, y_geometry, z_bottom]), self.centre
            )
            centre = 0.5 * (top + bottom)
            add_box(
                strut_faces,
                tuple(centre),
                (0.11, 0.11, float(abs(bottom[2] - top[2])) + 0.10),
            )
            wheel_centre = geometry_to_local(
                np.array([x_geometry, y_geometry, z_bottom - wheel_radius]),
                self.centre,
            )
            add_cylinder_x(
                wheel_faces,
                tuple(wheel_centre),
                wheel_radius,
                0.16,
                12,
            )
        struts = build_geom_node(
            "landing-gear-struts",
            strut_faces,
            make_material("landing-gear-struts", (0.35, 0.36, 0.38)),
        )
        struts.reparentTo(self.node)
        wheels = build_geom_node(
            "landing-gear-wheels",
            wheel_faces,
            make_material("landing-gear-wheels", (0.08, 0.08, 0.09)),
        )
        wheels.reparentTo(self.node)

    def update_controls(
        self,
        elevator: float,
        aileron: float,
        rudder: float,
    ) -> None:
        """Set the animated control-surface angles in degrees."""
        # Apply the elevator and rudder symmetrically.
        for key, (node, axis) in self.control_nodes.items():
            name, mirror = key
            if name == "Elevator":
                node.setP(elevator)
            elif name == "Rudder":
                node.setH(-rudder)
            elif name == "Aileron":
                node.setP(aileron if mirror > 0 else -aileron)

    def update_propeller(self, throttle: float, dt: float) -> None:
        """Spin the propeller at a throttle-dependent rate."""
        # Add an idle speed so the propeller always turns while airborne.
        self.propeller_angle = (
            self.propeller_angle + dt * (8.0 + 55.0 * throttle) * 360.0
        ) % 360.0
        self.propeller.setR(self.propeller_angle)


@dataclass
class Controls:
    """Hold the pilot's commanded control deflections and throttle setting."""

    elevator: float
    aileron: float
    rudder: float
    throttle: float


@dataclass
class AeroSnapshot:
    """Hold the aerodynamic quantities shown on the head-up display."""

    speed: float
    alpha: float
    beta: float
    lift_coefficient: float
    drag_coefficient: float
    load_factor: float


class FlightModel:
    """Real-time six-degree-of-freedom model built from AeroBuildup data."""

    def __init__(self) -> None:
        """Build the aircraft, trim it, and precompute the aerodynamic tables."""
        # Build the geometry and mass properties shared with the offline demo.
        self.aircraft = design.build_aircraft()
        self.mass_props = design.build_mass_properties()
        self.atmosphere = asb.Atmosphere(altitude=design.TRAJECTORY_ALTITUDE)
        # Trim the aircraft for the cruise speed and altitude.
        self.trim_alpha, self.trim_elevator = design.trim_aircraft(
            self.aircraft,
            self.atmosphere,
            self.mass_props,
        )
        self.trim_thrust = design.trim_thrust(
            self.aircraft,
            self.atmosphere,
            self.mass_props,
            self.trim_alpha,
            self.trim_elevator,
        )
        self.thrust_max = THRUST_SCALE * self.trim_thrust
        # Read the reference geometry and the moment transfer offset.
        self.area = self.aircraft.s_ref
        self.chord = self.aircraft.c_ref
        self.span = self.aircraft.b_ref
        self.offset_body = design.reference_offset_body(
            self.aircraft,
            self.mass_props,
        )
        # Build a longitudinal table with the trim elevator already applied.
        self.alpha_table = np.unique(
            np.concatenate(
                [
                    np.linspace(-10.0, 28.0, 39),
                    [self.trim_alpha],
                ]
            )
        )
        trimmed = self.aircraft.with_control_deflections(
            {"Elevator": self.trim_elevator}
        )
        op_point = asb.OperatingPoint(
            atmosphere=self.atmosphere,
            velocity=design.CRUISE_SPEED,
            alpha=self.alpha_table,
            beta=0.0,
        )
        table = asb.AeroBuildup(airplane=trimmed, op_point=op_point).run()
        self.cl_table = np.asarray(table["CL"], dtype=float).reshape(-1)
        self.cd_table = np.asarray(table["CD"], dtype=float).reshape(-1)
        self.cm_table = np.asarray(table["Cm"], dtype=float).reshape(-1)
        # Compute the rate derivatives at the trim condition.
        trim_point = asb.OperatingPoint(
            atmosphere=self.atmosphere,
            velocity=design.CRUISE_SPEED,
            alpha=self.trim_alpha,
            beta=0.0,
        )
        base = asb.AeroBuildup(
            airplane=trimmed,
            op_point=trim_point,
        ).run_with_stability_derivatives()
        self.rate_derivatives = {
            key: design.to_float(base[key])
            for key in (
                "CLq",
                "Cmq",
                "CYb",
                "CYp",
                "CYr",
                "Clb",
                "Clp",
                "Clr",
                "Cnb",
                "Cnp",
                "Cnr",
            )
        }
        # Compute the control derivatives about the trim condition.
        self.control_derivatives = {}
        for name in ("Aileron", "Elevator", "Rudder"):
            trim_deflection = self.trim_elevator if name == "Elevator" else 0.0
            positive = asb.AeroBuildup(
                airplane=trimmed.with_control_deflections(
                    {name: trim_deflection + 1.0}
                ),
                op_point=trim_point,
            ).run()
            negative = asb.AeroBuildup(
                airplane=trimmed.with_control_deflections(
                    {name: trim_deflection - 1.0}
                ),
                op_point=trim_point,
            ).run()
            self.control_derivatives[name] = {
                coefficient: (
                    design.to_float(positive[coefficient])
                    - design.to_float(negative[coefficient])
                )
                / math.radians(2.0)
                for coefficient in design.COEFFICIENT_NAMES
            }
        # Precompute a standard-atmosphere density table for the speed of flight.
        self.altitudes = np.linspace(0.0, 12000.0, 61)
        self.densities = np.array(
            [
                float(np.asarray(asb.Atmosphere(altitude=float(altitude)).density()))
                for altitude in self.altitudes
            ]
        )
        # Reuse one dynamics object to avoid allocating it inside the integrator.
        self.dynamics = asb.DynamicsRigidBody3DBodyEuler(mass_props=self.mass_props)
        self.last_snapshot = self.evaluate(
            self.initial_state(),
            Controls(self.trim_elevator, 0.0, 0.0, 0.5),
        )[2]

    def initial_state(self) -> np.ndarray:
        """Return the trimmed cruise state at the start position."""
        # Build the trimmed level-flight state and move it to the start point.
        state = design.build_initial_state(self.trim_alpha)
        state[0] = START_NORTH
        state[1] = START_EAST
        state[2] = -START_ALTITUDE
        state[8] = 0.0

        return state

    def evaluate(
        self,
        state: np.ndarray,
        controls: Controls,
    ) -> tuple[np.ndarray, np.ndarray, AeroSnapshot]:
        """Return the aerodynamic force, centre-of-gravity moment and display data."""
        # Unpack the body-axis velocity components.
        u_b, v_b, w_b = state[3], state[4], state[5]
        speed = max(float(math.sqrt(u_b * u_b + v_b * v_b + w_b * w_b)), 5.0)
        alpha = math.degrees(math.atan2(w_b, max(u_b, 1.0)))
        beta = math.degrees(math.atan2(v_b, max(math.hypot(u_b, w_b), 1.0)))
        alpha_model = float(np.clip(alpha, self.alpha_table[0], self.alpha_table[-1]))
        beta_model = float(np.clip(beta, -30.0, 30.0))
        # Interpolate the atmospheric density at the current altitude.
        density = float(np.interp(-state[2], self.altitudes, self.densities))
        dynamic_pressure = 0.5 * density * speed * speed
        # Non-dimensionalise the body rates.
        p_hat = state[9] * self.span / (2.0 * speed)
        q_hat = state[10] * self.chord / (2.0 * speed)
        r_hat = state[11] * self.span / (2.0 * speed)
        # Convert the control deflections and remove the trim elevator.
        elevator = math.radians(controls.elevator - self.trim_elevator)
        aileron = math.radians(controls.aileron)
        rudder = math.radians(controls.rudder)
        rates = self.rate_derivatives
        elevator_derivatives = self.control_derivatives["Elevator"]
        aileron_derivatives = self.control_derivatives["Aileron"]
        rudder_derivatives = self.control_derivatives["Rudder"]
        # Build the six aerodynamic coefficients.
        lift_coefficient = (
            float(np.interp(alpha_model, self.alpha_table, self.cl_table))
            + rates["CLq"] * q_hat
            + elevator_derivatives["CL"] * elevator
        )
        drag_coefficient = (
            float(np.interp(alpha_model, self.alpha_table, self.cd_table))
            + elevator_derivatives["CD"] * elevator
        )
        pitching_moment = (
            float(np.interp(alpha_model, self.alpha_table, self.cm_table))
            + rates["Cmq"] * q_hat
            + elevator_derivatives["Cm"] * elevator
        )
        side_force = (
            rates["CYb"] * math.radians(beta_model)
            + rates["CYp"] * p_hat
            + rates["CYr"] * r_hat
            + aileron_derivatives["CY"] * aileron
            + rudder_derivatives["CY"] * rudder
        )
        rolling_moment = (
            rates["Clb"] * math.radians(beta_model)
            + rates["Clp"] * p_hat
            + rates["Clr"] * r_hat
            + aileron_derivatives["Cl"] * aileron
            + rudder_derivatives["Cl"] * rudder
        )
        yawing_moment = (
            rates["Cnb"] * math.radians(beta_model)
            + rates["Cnp"] * p_hat
            + rates["Cnr"] * r_hat
            + aileron_derivatives["Cn"] * aileron
            + rudder_derivatives["Cn"] * rudder
        )
        # Convert the coefficients into body-axis forces and moments.
        lift = dynamic_pressure * self.area * lift_coefficient
        drag = dynamic_pressure * self.area * drag_coefficient
        side = dynamic_pressure * self.area * side_force
        alpha_radians = math.radians(alpha_model)
        force = np.array(
            [
                lift * math.sin(alpha_radians) - drag * math.cos(alpha_radians),
                side,
                -lift * math.cos(alpha_radians) - drag * math.sin(alpha_radians),
            ]
        )
        moment_reference = np.array(
            [
                dynamic_pressure * self.area * self.span * rolling_moment,
                dynamic_pressure * self.area * self.chord * pitching_moment,
                dynamic_pressure * self.area * self.span * yawing_moment,
            ]
        )
        moment = moment_reference + np.cross(self.offset_body, force)
        # Package the display data.
        snapshot = AeroSnapshot(
            speed=speed,
            alpha=alpha,
            beta=beta,
            lift_coefficient=lift_coefficient,
            drag_coefficient=drag_coefficient,
            load_factor=float(-force[2] / (self.mass_props.mass * design.GRAVITY)),
        )

        return force, moment, snapshot

    def derivatives(
        self,
        state: np.ndarray,
        controls: Controls,
        thrust: float,
    ) -> np.ndarray:
        """Return the twelve state derivatives at one state."""
        # Compute the aerodynamic loads and the gravity components in body axes.
        force, moment, _ = self.evaluate(state, controls)
        phi, theta = state[6], state[7]
        weight = self.mass_props.mass * design.GRAVITY
        sine_theta = math.sin(theta)
        cosine_theta = math.cos(theta)
        sine_phi = math.sin(phi)
        cosine_phi = math.cos(phi)
        gravity = np.array(
            [
                -sine_theta * weight,
                sine_phi * cosine_theta * weight,
                cosine_phi * cosine_theta * weight,
            ]
        )
        # Fill the reusable dynamics object with the resultant loads.
        dynamics = self.dynamics
        (
            dynamics.x_e,
            dynamics.y_e,
            dynamics.z_e,
            dynamics.u_b,
            dynamics.v_b,
            dynamics.w_b,
            dynamics.phi,
            dynamics.theta,
            dynamics.psi,
            dynamics.p,
            dynamics.q,
            dynamics.r,
        ) = state
        dynamics.Fx_b = float(force[0] + thrust + gravity[0])
        dynamics.Fy_b = float(force[1] + gravity[1])
        dynamics.Fz_b = float(force[2] + gravity[2])
        dynamics.Mx_b = float(moment[0])
        dynamics.My_b = float(moment[1])
        dynamics.Mz_b = float(moment[2])
        derivatives = dynamics.state_derivatives()

        return np.array(
            [derivatives[name] for name in design.STATE_NAMES],
            dtype=float,
        )

    def step(
        self,
        state: np.ndarray,
        controls: Controls,
        dt: float,
    ) -> np.ndarray:
        """Advance the state by one fixed step with the classical Runge-Kutta method."""
        # Use the throttle to set the constant thrust over the step.
        thrust = controls.throttle * self.thrust_max
        first = self.derivatives(state, controls, thrust)
        second = self.derivatives(state + 0.5 * dt * first, controls, thrust)
        third = self.derivatives(state + 0.5 * dt * second, controls, thrust)
        fourth = self.derivatives(state + dt * third, controls, thrust)

        return state + dt / 6.0 * (first + 2.0 * second + 2.0 * third + fourth)


def build_ground_texture() -> Texture:
    """Return a tiled procedural patchwork-of-fields texture."""
    # Start from a mid-green base and scatter broad field patches.
    size = 256
    rng = np.random.default_rng(SCENERY_SEED)
    base = np.array([0.19, 0.34, 0.15])
    field = np.tile(base, (size, size, 1))
    for _ in range(90):
        start_x = int(rng.integers(0, size))
        start_y = int(rng.integers(0, size))
        width = int(rng.integers(10, 70))
        height = int(rng.integers(10, 70))
        tint = np.clip(base + rng.normal(0.0, 0.045, 3), 0.0, 1.0)
        field[
            start_y : min(size, start_y + height),
            start_x : min(size, start_x + width),
        ] = tint
    # Add fine noise and a few lighter tracks.
    field += rng.normal(0.0, 0.012, field.shape)
    for _ in range(8):
        row = int(rng.integers(0, size))
        field[row : row + 2, :, :] = np.clip(
            base + np.array([0.06, 0.03, -0.01]),
            0.0,
            1.0,
        )
    field = np.clip(field, 0.0, 1.0)
    # Copy the array into a Panda image and upload it as a repeating texture.
    image = PNMImage(size, size, 3)
    for y in range(size):
        for x in range(size):
            image.setXel(
                x,
                y,
                float(field[y, x, 0]),
                float(field[y, x, 1]),
                float(field[y, x, 2]),
            )
    texture = Texture("ground")
    texture.load(image)
    texture.setWrapU(Texture.WMRepeat)
    texture.setWrapV(Texture.WMRepeat)
    texture.setMinfilter(Texture.FTLinearMipmapLinear)
    texture.setMagfilter(Texture.FTLinear)

    return texture


def build_cloud_texture() -> Texture:
    """Return a soft, noisy cloud sprite texture with transparency."""
    # Generate a radial blob with smoothed noise.
    size = 64
    rng = np.random.default_rng(SCENERY_SEED + 1)
    noise = rng.normal(0.0, 1.0, (size, size))
    for _ in range(2):
        noise = (
            noise
            + np.roll(noise, 1, axis=0)
            + np.roll(noise, -1, axis=0)
            + np.roll(noise, 1, axis=1)
            + np.roll(noise, -1, axis=1)
        ) / 5.0
    coordinates = np.mgrid[0:size, 0:size]
    offset_x = (coordinates[1] - size / 2.0) / (size / 2.0)
    offset_y = (coordinates[0] - size / 2.0) / (size / 2.0)
    radius = np.sqrt(offset_x * offset_x + offset_y * offset_y)
    alpha = np.exp(-((radius / 0.55) ** 2)) * (0.75 + 0.25 * noise)
    alpha = np.clip(alpha, 0.0, 0.95)
    # Write the white sprite and its alpha channel into a Panda image.
    image = PNMImage(size, size, 4)
    for y in range(size):
        for x in range(size):
            image.setXel(x, y, 1.0, 1.0, 1.0)
            image.setAlpha(x, y, float(alpha[y, x]))
    texture = Texture("cloud")
    texture.load(image)
    texture.setMinfilter(Texture.FTLinear)
    texture.setMagfilter(Texture.FTLinear)

    return texture


def build_sky_texture() -> Texture:
    """Return a vertical sky gradient from a pale horizon to a deep blue zenith."""
    # Build a narrow image whose height carries the gradient. Panda samples the
    # last row at v = 0, so store the horizon colour there.
    size = 256
    image = PNMImage(4, size, 3)
    deep = np.array([0.24, 0.46, 0.80])
    pale = np.array([0.66, 0.78, 0.90])
    for y in range(size):
        blend = y / (size - 1)
        colour = deep + (pale - deep) * blend
        for x in range(4):
            image.setXel(
                x,
                y,
                float(colour[0]),
                float(colour[1]),
                float(colour[2]),
            )
    texture = Texture("sky")
    texture.load(image)
    texture.setWrapU(Texture.WMClamp)
    texture.setWrapV(Texture.WMClamp)
    texture.setMinfilter(Texture.FTLinear)
    texture.setMagfilter(Texture.FTLinear)

    return texture


def build_sky_dome(radius: float, texture: Texture) -> NodePath:
    """Build an inward-facing dome that carries the sky gradient."""
    # Sweep a spherical cap from below the horizon up to the zenith.
    latitude_steps = 24
    longitude_steps = 32
    lowest = -0.30
    data = GeomVertexData("sky", GeomVertexFormat.getV3n3t2(), Geom.UHStatic)
    data.setNumRows((latitude_steps + 1) * longitude_steps)
    vertex_writer = GeomVertexWriter(data, "vertex")
    normal_writer = GeomVertexWriter(data, "normal")
    texture_writer = GeomVertexWriter(data, "texcoord")
    for latitude in range(latitude_steps + 1):
        height = lowest + (1.0 - lowest) * latitude / latitude_steps
        ring = math.sqrt(max(1.0 - height * height, 0.0))
        for longitude in range(longitude_steps):
            angle = 2.0 * math.pi * longitude / longitude_steps
            x = ring * math.cos(angle)
            y = ring * math.sin(angle)
            vertex_writer.addData3(radius * x, radius * y, radius * height)
            normal_writer.addData3(-x, -y, -height)
            texture_writer.addData2(
                longitude / longitude_steps,
                min(max(height, 0.0) / 0.45, 1.0),
            )
    # Wind each quad so that its inward-facing side is visible.
    triangles = GeomTriangles(Geom.UHStatic)
    for latitude in range(latitude_steps):
        for longitude in range(longitude_steps):
            next_longitude = (longitude + 1) % longitude_steps
            first = latitude * longitude_steps + longitude
            second = latitude * longitude_steps + next_longitude
            third = (latitude + 1) * longitude_steps + next_longitude
            fourth = (latitude + 1) * longitude_steps + longitude
            triangles.addVertices(first, third, second)
            triangles.addVertices(first, fourth, third)
    triangles.closePrimitive()
    geometry = Geom(data)
    geometry.addPrimitive(triangles)
    node = GeomNode("sky")
    node.addGeom(geometry)
    path = NodePath(node)
    path.setTexture(texture)
    path.setLightOff()
    path.setFogOff()
    path.setDepthTest(False)
    path.setDepthWrite(False)
    path.setBin("background", 0)
    path.setTwoSided(False)

    return path


class SyntheticWorld:
    """Build the terrain, runway, scenery, clouds and lighting."""

    def __init__(self, render: NodePath) -> None:
        """Create the synthetic environment under the supplied render node."""
        self.render = render
        self.ground_texture = build_ground_texture()
        self.cloud_texture = build_cloud_texture()
        self.sky_texture = build_sky_texture()
        self._build_lighting()
        self._build_sky()
        self._build_ground()
        self._build_runway()
        self._build_scenery()
        self._build_clouds()

    def _build_sky(self) -> None:
        """Add the gradient sky dome that follows the camera."""
        self.sky = build_sky_dome(28000.0, self.sky_texture)
        self.sky.reparentTo(self.render)

    def _build_lighting(self) -> None:
        """Add a warm sun, cool ambient fill and distance fog."""
        # Light the scene from the upper south-east.
        sunlight = DirectionalLight("sunlight")
        sunlight.setColor(Vec4(1.0, 0.97, 0.90, 1.0))
        sunlight.setDirection(Vec3(-0.38, 0.52, -0.78))
        sun = self.render.attachNewNode(sunlight)
        self.render.setLight(sun)
        ambient = AmbientLight("ambient")
        ambient.setColor(Vec4(0.50, 0.54, 0.60, 1.0))
        ambient_node = self.render.attachNewNode(ambient)
        self.render.setLight(ambient_node)
        # Blend the terrain into the horizon.
        fog = Fog("distance-fog")
        fog.setColor(Vec4(0.62, 0.74, 0.88, 1.0))
        fog.setLinearRange(4500.0, 19000.0)
        self.render.setFog(fog)
        self.render.setShaderAuto()

    def _build_ground(self) -> None:
        """Add the grassy ground plane."""
        # Cover a forty-kilometre square with a repeating field texture.
        ground = build_textured_quad(
            "ground",
            40000.0,
            40000.0,
            self.ground_texture,
            64.0,
        )
        ground.reparentTo(self.render)

    def _build_runway(self) -> None:
        """Add the runway, taxiway and painted markings."""
        # Add the asphalt runway and the parallel taxiway.
        runway_faces = []
        add_flat_quad(runway_faces, 0.0, 0.0, 60.0, 2000.0, 0.10)
        runway = build_geom_node(
            "runway",
            runway_faces,
            make_material("runway", (0.15, 0.15, 0.16)),
        )
        runway.reparentTo(self.render)
        taxiway_faces = []
        add_flat_quad(taxiway_faces, 120.0, -250.0, 24.0, 700.0, 0.08)
        add_flat_quad(taxiway_faces, 75.0, -250.0, 120.0, 40.0, 0.08)
        taxiway = build_geom_node(
            "taxiway",
            taxiway_faces,
            make_material("taxiway", (0.21, 0.21, 0.22)),
        )
        taxiway.reparentTo(self.render)
        # Paint the edge lines, centreline dashes and threshold bars.
        marking_faces = []
        add_flat_quad(marking_faces, -27.0, 0.0, 1.4, 2000.0, 0.24)
        add_flat_quad(marking_faces, 27.0, 0.0, 1.4, 2000.0, 0.24)
        for dash in range(-13, 14):
            add_flat_quad(marking_faces, 0.0, dash * 75.0, 1.2, 35.0, 0.24)
        for end in (-1.0, 1.0):
            for bar in range(-4, 5):
                add_flat_quad(
                    marking_faces,
                    bar * 6.5,
                    end * 940.0,
                    2.6,
                    32.0,
                    0.24,
                )
        markings = build_geom_node(
            "runway-markings",
            marking_faces,
            make_material("runway-markings", (0.92, 0.92, 0.88)),
        )
        markings.reparentTo(self.render)

    def _build_scenery(self) -> None:
        """Scatter trees, buildings and distant hills around the runway."""
        # Use one deterministic random stream for all scenery.
        rng = np.random.default_rng(SCENERY_SEED + 2)
        # Build combined tree meshes grouped by canopy colour.
        trunk_faces = []
        canopy_faces = [[], [], []]
        placed = 0
        while placed < 520:
            east = float(rng.uniform(-4500.0, 4500.0))
            north = float(rng.uniform(-5000.0, 5000.0))
            # Keep the runway and its approach clear.
            if abs(east) < 300.0 and abs(north) < 1300.0:
                continue
            scale = float(rng.uniform(0.7, 1.5))
            trunk_height = 4.0 * scale
            add_box(
                trunk_faces,
                (east, north, trunk_height / 2.0),
                (0.55 * scale, 0.55 * scale, trunk_height),
            )
            add_cone(
                canopy_faces[int(rng.integers(0, 3))],
                (east, north, trunk_height),
                2.8 * scale,
                6.5 * scale,
                7,
            )
            placed += 1
        trunk = build_geom_node(
            "tree-trunks",
            trunk_faces,
            make_material("tree-trunks", (0.30, 0.20, 0.12)),
        )
        trunk.reparentTo(self.render)
        canopy_colours = (
            (0.13, 0.30, 0.13),
            (0.17, 0.36, 0.15),
            (0.21, 0.41, 0.18),
        )
        for index, faces in enumerate(canopy_faces):
            canopy = build_geom_node(
                f"tree-canopies-{index}",
                faces,
                make_material(f"tree-canopies-{index}", canopy_colours[index]),
            )
            canopy.reparentTo(self.render)
        # Add a small town of simple buildings beside the runway.
        building_faces = [[], []]
        for _ in range(34):
            east = float(rng.uniform(160.0, 1400.0)) * float(rng.choice([-1.0, 1.0]))
            north = float(rng.uniform(-1000.0, 1000.0))
            width = float(rng.uniform(14.0, 40.0))
            depth = float(rng.uniform(14.0, 40.0))
            height = float(rng.uniform(8.0, 26.0))
            add_box(
                building_faces[int(rng.integers(0, 2))],
                (east, north, height / 2.0),
                (width, depth, height),
            )
        building_colours = ((0.55, 0.52, 0.48), (0.42, 0.45, 0.50))
        for index, faces in enumerate(building_faces):
            buildings = build_geom_node(
                f"buildings-{index}",
                faces,
                make_material(f"buildings-{index}", building_colours[index]),
            )
            buildings.reparentTo(self.render)
        # Ring the horizon with low-poly hills.
        hill_faces = []
        for _ in range(18):
            angle = float(rng.uniform(0.0, 2.0 * math.pi))
            distance = float(rng.uniform(4500.0, 9500.0))
            east = distance * math.cos(angle)
            north = distance * math.sin(angle)
            add_cone(
                hill_faces,
                (east, north, 0.0),
                float(rng.uniform(500.0, 1800.0)),
                float(rng.uniform(140.0, 430.0)),
                int(rng.integers(7, 11)),
            )
        hills = build_geom_node(
            "hills",
            hill_faces,
            make_material("hills", (0.20, 0.29, 0.18)),
        )
        hills.reparentTo(self.render)

    def _build_clouds(self) -> None:
        """Add camera-facing cloud sprites at a few different altitudes."""
        # Scatter clusters of three sprites each so the clouds look soft.
        rng = np.random.default_rng(SCENERY_SEED + 3)
        self.clouds: list[NodePath] = []
        for _ in range(26):
            centre_east = float(rng.uniform(-9000.0, 9000.0))
            centre_north = float(rng.uniform(-9000.0, 9000.0))
            centre_height = float(rng.uniform(850.0, 1650.0))
            base_size = float(rng.uniform(320.0, 650.0))
            for _ in range(int(rng.integers(2, 4))):
                size = base_size * float(rng.uniform(0.7, 1.2))
                cloud = build_cloud_quad(
                    "cloud",
                    size,
                    size * float(rng.uniform(0.45, 0.7)),
                    self.cloud_texture,
                )
                cloud.setPos(
                    Vec3(
                        centre_east + float(rng.uniform(-base_size, base_size)),
                        centre_north + float(rng.uniform(-base_size, base_size)),
                        centre_height + float(rng.uniform(-60.0, 60.0)),
                    )
                )
                cloud.setTransparency(TransparencyAttrib.MAlpha)
                cloud.setDepthWrite(False)
                cloud.setLightOff()
                cloud.setColorScale(Vec4(1.0, 1.0, 1.0, 0.82))
                cloud.reparentTo(self.render)
                self.clouds.append(cloud)

    def update_environment(self, camera_position: Vec3) -> None:
        """Keep the sky centred on the camera and turn the clouds towards it."""
        # Recentre the sky dome so its horizon always surrounds the camera.
        self.sky.setPos(camera_position)
        # Aim each sprite's local forward axis at the camera while keeping it upright.
        for cloud in self.clouds:
            cloud.lookAt(camera_position, Vec3(0.0, 0.0, 1.0))


class SimulatorApp(ShowBase):
    """Drive the interactive simulator window, physics, camera and HUD."""

    def __init__(self, window_type: str = "onscreen") -> None:
        """Start Panda3D, build the world and begin the task loop."""
        super().__init__(windowType=window_type)
        self.disableMouse()
        self.setBackgroundColor(0.60, 0.73, 0.89)
        self.camLens.setNearFar(0.2, 45000.0)
        # Build the flight model before the visual model so the trim is known.
        self.flight_model = FlightModel()
        self.world = SyntheticWorld(self.render)
        self.aircraft = AircraftVisual(
            self.render,
            self.flight_model.aircraft,
            self.flight_model.mass_props,
        )
        # Set the initial state and controls.
        self.state = self.flight_model.initial_state()
        self.controls = Controls(
            self.flight_model.trim_elevator,
            0.0,
            0.0,
            self.flight_model.trim_thrust / self.flight_model.thrust_max,
        )
        self.keys: set[str] = set()
        self.pitch_input = 0.0
        self.roll_input = 0.0
        self.yaw_input = 0.0
        self.camera_mode = 0
        self.camera_position = Vec3(0.0, 0.0, 0.0)
        self.camera_target = Vec3(0.0, 0.0, 0.0)
        self.camera_snap = True
        self.physics_accumulator = 0.0
        self.paused = False
        self.crashed = False
        self.help_visible = True
        self.help_timer = 0.0
        self.hud_timer = 0.0
        # Build the heads-up display and key bindings.
        self._build_hud()
        self._bind_keys()
        self._update_visual()
        self._update_camera(0.0)
        self._update_hud()
        self.taskMgr.add(self._update, "simulator-update")

    def _build_hud(self) -> None:
        """Create the head-up display, reticle, throttle bar and help overlay."""
        # Build the primary readouts in the top-left and top-right corners.
        self.speed_text = self._make_text((-1.27, 0.88), 0.062)
        self.altitude_text = self._make_text((-1.27, 0.79), 0.062)
        self.vertical_speed_text = self._make_text((-1.27, 0.70), 0.062)
        self.heading_text = self._make_text((0.70, 0.88), 0.062)
        self.throttle_text = self._make_text((0.70, 0.79), 0.062)
        self.alpha_text = self._make_text((0.70, 0.70), 0.062)
        self.bank_text = self._make_text((0.70, 0.61), 0.062)
        self.status_text = self._make_text((-1.27, -0.86), 0.052)
        # Build a simple fixed reticle at the screen centre.
        reticle_colour = (1.0, 1.0, 1.0, 0.75)
        for frame_size in (
            (-0.060, 0.060, -0.003, 0.003),
            (-0.003, 0.003, -0.060, 0.060),
        ):
            DirectFrame(
                parent=self.aspect2d,
                frameColor=reticle_colour,
                frameSize=frame_size,
            )
        # Build a vertical throttle bar on the right-hand side.
        DirectFrame(
            parent=self.aspect2d,
            frameColor=(0.05, 0.05, 0.06, 0.65),
            frameSize=(-0.018, 0.018, -0.21, 0.21),
            pos=(1.25, 0.0, -0.70),
        )
        self.throttle_bar = DirectFrame(
            parent=self.aspect2d,
            frameColor=(0.30, 0.90, 0.45, 0.90),
            frameSize=(-0.012, 0.012, -0.20, 0.20),
            pos=(1.25, 0.0, -0.70),
        )
        self._make_text((1.19, -0.44), 0.044, "THR")
        # Build the help overlay with a translucent backing panel.
        self.help_root = self.aspect2d.attachNewNode("help")
        DirectFrame(
            parent=self.help_root,
            frameColor=(0.03, 0.05, 0.08, 0.72),
            frameSize=(-1.32, 0.30, -0.82, 0.76),
            pos=(0.0, 0.3, 0.0),
        )
        help_text = (
            "FLIGHT CONTROLS\n"
            "W / S or Up / Down    Pitch up / down\n"
            "A / D or Left / Right  Roll left / right\n"
            "Q / E                  Yaw left / right\n"
            "R / F                  Throttle up / down\n"
            "C                      Change camera\n"
            "P                      Pause\n"
            "X                      Reset flight\n"
            "H                      Toggle this help\n"
            "Esc                    Quit"
        )
        OnscreenText(
            parent=self.help_root,
            text=help_text,
            pos=(-1.26, 0.66),
            scale=0.052,
            fg=(1.0, 1.0, 1.0, 1.0),
            shadow=(0.0, 0.0, 0.0, 0.85),
            align=TextNode.ALeft,
            mayChange=False,
        )
        # Build the pause and crash messages in the centre of the screen.
        self.pause_text = OnscreenText(
            parent=self.aspect2d,
            text="PAUSED",
            pos=(0.0, 0.0),
            scale=0.13,
            fg=(1.0, 0.95, 0.55, 1.0),
            shadow=(0.0, 0.0, 0.0, 0.85),
            mayChange=False,
        )
        self.pause_text.hide()
        self.crash_text = OnscreenText(
            parent=self.aspect2d,
            text="CRASHED\nPress X to reset",
            pos=(0.0, 0.0),
            scale=0.10,
            fg=(1.0, 0.55, 0.50, 1.0),
            shadow=(0.0, 0.0, 0.0, 0.85),
            align=TextNode.ACenter,
            mayChange=False,
        )
        self.crash_text.hide()

    def _make_text(
        self,
        position: tuple[float, float],
        scale: float,
        text: str = "",
    ) -> OnscreenText:
        """Create one left-aligned head-up display line."""
        return OnscreenText(
            parent=self.aspect2d,
            text=text,
            pos=position,
            scale=scale,
            fg=(1.0, 1.0, 1.0, 1.0),
            shadow=(0.0, 0.0, 0.0, 0.85),
            align=TextNode.ALeft,
            mayChange=True,
        )

    def _bind_keys(self) -> None:
        """Bind the keyboard controls used by the simulator."""
        # Bind every movement key on press and release.
        for key in ("w", "s", "a", "d", "q", "e", "r", "f"):
            self.accept(key, self._set_key, [key, True])
            self.accept(f"{key}-up", self._set_key, [key, False])
        for key in ("arrow_up", "arrow_down", "arrow_left", "arrow_right"):
            self.accept(key, self._set_key, [key, True])
            self.accept(f"{key}-up", self._set_key, [key, False])
        # Bind the one-shot commands.
        self.accept("c", self._cycle_camera)
        self.accept("p", self._toggle_pause)
        self.accept("x", self._reset_flight)
        self.accept("h", self._toggle_help)
        self.accept("escape", self.userExit)

    def _set_key(self, key: str, pressed: bool) -> None:
        """Record the state of a movement key."""
        if pressed:
            self.keys.add(key)
        else:
            self.keys.discard(key)

    def _cycle_camera(self) -> None:
        """Advance to the next camera mode."""
        self.camera_mode = (self.camera_mode + 1) % len(CAMERA_MODES)
        self.camera_snap = True

    def _toggle_pause(self) -> None:
        """Pause or resume the physics."""
        if self.crashed:
            return
        self.paused = not self.paused
        self.pause_text.show() if self.paused else self.pause_text.hide()

    def _toggle_help(self) -> None:
        """Show or hide the keyboard help overlay."""
        self.help_visible = not self.help_visible
        self.help_timer = 0.0
        self.help_root.show() if self.help_visible else self.help_root.hide()

    def _reset_flight(self) -> None:
        """Return the aircraft to the trimmed start state."""
        # Restore the trimmed state and the cruise throttle setting.
        self.state = self.flight_model.initial_state()
        self.controls = Controls(
            self.flight_model.trim_elevator,
            0.0,
            0.0,
            self.flight_model.trim_thrust / self.flight_model.thrust_max,
        )
        self.pitch_input = 0.0
        self.roll_input = 0.0
        self.yaw_input = 0.0
        self.physics_accumulator = 0.0
        self.paused = False
        self.crashed = False
        self.pause_text.hide()
        self.crash_text.hide()
        self.camera_snap = True
        self._update_visual()
        self._update_camera(0.0)
        self._update_hud()

    def _target_axis(
        self, positive: tuple[str, ...], negative: tuple[str, ...]
    ) -> float:
        """Return a smoothed -1, 0 or 1 command from the pressed keys."""
        forward = any(key in self.keys for key in positive)
        backward = any(key in self.keys for key in negative)

        return float(forward) - float(backward)

    def _update_controls(self, dt: float) -> None:
        """Smooth the stick inputs and convert them into control deflections."""
        # Smooth the three stick axes with a first-order filter.
        blend = 1.0 - math.exp(-CONTROL_SMOOTHING * dt)
        target_pitch = self._target_axis(
            ("w", "arrow_up"),
            ("s", "arrow_down"),
        )
        target_roll = self._target_axis(
            ("a", "arrow_left"),
            ("d", "arrow_right"),
        )
        target_yaw = self._target_axis(("q",), ("e",))
        self.pitch_input += (target_pitch - self.pitch_input) * blend
        self.roll_input += (target_roll - self.roll_input) * blend
        self.yaw_input += (target_yaw - self.yaw_input) * blend
        # Convert the stick inputs into absolute deflections.
        self.controls.elevator = (
            self.flight_model.trim_elevator - self.pitch_input * MAX_ELEVATOR
        )
        self.controls.aileron = self.roll_input * MAX_AILERON
        self.controls.rudder = -self.yaw_input * MAX_RUDDER
        # Integrate the throttle setting while the keys are held.
        if "r" in self.keys:
            self.controls.throttle = min(
                1.0, self.controls.throttle + THROTTLE_RATE * dt
            )
        if "f" in self.keys:
            self.controls.throttle = max(
                0.0, self.controls.throttle - THROTTLE_RATE * dt
            )

    def _update_visual(self) -> None:
        """Place the aircraft model at the current state."""
        # Map north-east-down to Panda3D east-north-up.
        self.aircraft.node.setPos(
            Vec3(float(self.state[1]), float(self.state[0]), float(-self.state[2]))
        )
        self.aircraft.node.setHpr(
            -math.degrees(float(self.state[8])),
            math.degrees(float(self.state[7])),
            math.degrees(float(self.state[6])),
        )
        self.aircraft.update_controls(
            self.controls.elevator,
            self.controls.aileron,
            self.controls.rudder,
        )

    def _update_camera(self, dt: float) -> None:
        """Move the active camera into its current viewing position."""
        # Read the aircraft position, orientation and local axes.
        node = self.aircraft.node
        position = node.getPos(self.render)
        rotation = node.getQuat(self.render)
        forward = rotation.xform(Vec3(0.0, 1.0, 0.0))
        right = rotation.xform(Vec3(1.0, 0.0, 0.0))
        up = rotation.xform(Vec3(0.0, 0.0, 1.0))
        # Choose the desired camera position and look-at point for this mode.
        if CAMERA_MODES[self.camera_mode] == "Cockpit":
            # Hide the aircraft so the view from the pilot's seat is unobstructed.
            self.aircraft.node.hide()
            cockpit = position + rotation.xform(Vec3(0.0, 0.655, 0.50))
            self.camera.setPos(cockpit)
            self.camera.lookAt(cockpit + forward * 200.0 + up * 2.0, up)
            self.camLens.setFov(82.0)
            self.camera_snap = True

            return
        self.aircraft.node.show()
        if CAMERA_MODES[self.camera_mode] == "Wing":
            desired_position = position + right * 15.0 - forward * 7.0 + up * 4.0
            desired_target = position + forward * 2.0
            time_constant = 0.20
            fov = 58.0
        else:
            desired_position = position - forward * 30.0 + up * 8.0
            desired_target = position + forward * 14.0 + up * 1.5
            time_constant = 0.16
            fov = 68.0
        # Snap the camera after a reset and smooth it afterwards.
        if self.camera_snap or dt <= 0.0:
            self.camera_position = desired_position
            self.camera_target = desired_target
            self.camera_snap = False
        else:
            blend = 1.0 - math.exp(-dt / time_constant)
            self.camera_position += (desired_position - self.camera_position) * blend
            self.camera_target += (desired_target - self.camera_target) * blend
        self.camera.setPos(self.camera_position)
        self.camera.lookAt(self.camera_target, Vec3(0.0, 0.0, 1.0))
        self.camLens.setFov(fov)

    def _update_hud(self) -> None:
        """Refresh the head-up display and throttle bar."""
        # Read the state and the latest aerodynamic snapshot.
        snapshot = self.flight_model.last_snapshot
        theta = float(self.state[7])
        phi = float(self.state[6])
        vertical_speed = -(
            -math.sin(theta) * float(self.state[3])
            + math.sin(phi) * math.cos(theta) * float(self.state[4])
            + math.cos(phi) * math.cos(theta) * float(self.state[5])
        )
        heading = math.degrees(float(self.state[8])) % 360.0
        self.speed_text.setText(f"SPEED  {snapshot.speed:5.1f} m/s")
        self.altitude_text.setText(f"ALT    {-float(self.state[2]):5.0f} m")
        self.vertical_speed_text.setText(f"V/S    {vertical_speed:+5.1f} m/s")
        self.heading_text.setText(f"HDG    {heading:03.0f} deg")
        self.throttle_text.setText(f"THR    {self.controls.throttle * 100.0:3.0f} %")
        self.alpha_text.setText(f"AOA    {snapshot.alpha:+5.1f} deg")
        self.bank_text.setText(f"BANK   {math.degrees(phi):+5.1f} deg")
        self.status_text.setText(
            f"G {snapshot.load_factor:4.2f}   "
            f"CL {snapshot.lift_coefficient:4.2f}   "
            f"L/D {snapshot.lift_coefficient / max(snapshot.drag_coefficient, 1e-6):5.1f}   "
            f"CAM {CAMERA_MODES[self.camera_mode]}"
        )
        # Grow the throttle bar upwards from its base to match the setting.
        self.throttle_bar["frameSize"] = (
            -0.012,
            0.012,
            -0.20,
            -0.20 + 0.40 * float(self.controls.throttle),
        )

    def _check_crash(self) -> None:
        """Stop the simulation if the aircraft reaches the ground."""
        # Treat the ground as the runway surface plus a small gear clearance.
        if float(self.state[2]) > -1.6:
            self.crashed = True
            self.physics_accumulator = 0.0
            self.crash_text.show()

    def _update(self, task: Task) -> int:
        """Advance physics, visuals, camera and display once per frame."""
        # Clamp the frame time so that a stalled window cannot explode the physics.
        dt = min(self.clock.getDt(), 0.10)
        # Animate the propeller even while paused.
        self.aircraft.update_propeller(self.controls.throttle, dt)
        if not self.paused and not self.crashed:
            self._update_controls(dt)
            self.physics_accumulator += dt
            steps = 0
            while (
                self.physics_accumulator >= PHYSICS_STEP and steps < MAX_PHYSICS_STEPS
            ):
                self.state = self.flight_model.step(
                    self.state,
                    self.controls,
                    PHYSICS_STEP,
                )
                self.physics_accumulator -= PHYSICS_STEP
                steps += 1
                # Stop the loop as soon as a crash is detected.
                self._check_crash()
                if self.crashed:
                    break
            if steps == MAX_PHYSICS_STEPS:
                self.physics_accumulator = 0.0
            # Refresh the aerodynamic display data after the final step.
            _, _, self.flight_model.last_snapshot = self.flight_model.evaluate(
                self.state,
                self.controls,
            )
        # Auto-hide the help overlay after the first few seconds.
        if self.help_visible and not self.crashed:
            self.help_timer += dt
            if self.help_timer > 9.0:
                self.help_visible = False
                self.help_root.hide()
        # Update the visual model and the camera.
        self._update_visual()
        self._update_camera(dt)
        self.world.update_environment(self.camera.getPos(self.render))
        # Refresh the text at a modest rate to avoid rebuilding textures every frame.
        self.hud_timer += dt
        if self.hud_timer >= 0.08:
            self.hud_timer = 0.0
            self._update_hud()

        return Task.cont


def run_smoke_test() -> None:
    """Build the simulator offscreen, advance it, and save screenshots."""
    # Start Panda3D without a visible window or an audio device.
    loadPrcFileData("", "window-type offscreen")
    loadPrcFileData("", "audio-library-name null")
    app = SimulatorApp(window_type="offscreen")
    # Hide the help panel so that the screenshots show the world clearly.
    app.help_visible = False
    app.help_root.hide()
    output_directory = Path(__file__).resolve().parent / "output"
    output_directory.mkdir(parents=True, exist_ok=True)
    # Capture each camera mode after letting the camera settle.
    for index, mode in enumerate(CAMERA_MODES):
        app.camera_mode = index
        app.camera_snap = True
        for _ in range(8):
            app.taskMgr.step()
        output_path = output_directory / f"panda3d_smoke_{mode.lower()}.png"
        screenshot = app.win.getScreenshot()
        screenshot.write(Filename.fromOsSpecific(str(output_path)))
        print(f"Smoke-test screenshot written to {output_path}")
    app.destroy()


def main() -> None:
    """Run the interactive simulator or the offscreen smoke test."""
    # Check for the smoke-test flag before opening a window.
    if "--smoke-test" in sys.argv:
        run_smoke_test()

        return
    app = SimulatorApp()
    app.run()


if __name__ == "__main__":
    main()
