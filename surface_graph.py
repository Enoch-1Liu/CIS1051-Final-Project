
import os
from manimlib import *
import numpy as np
import sympy as sp

class SurfaceScene(Scene):
    def construct(self):

        # Get inputs
        equation = os.environ.get("EQUATION_STR", "sin(x)+2")
        a = float(os.environ.get("X_MIN", 0))
        b = float(os.environ.get("X_MAX", 6))
        axis = os.environ.get("AXIS", "X-axis")

        x = sp.Symbol("x", real=True)
        expr = sp.sympify(equation, locals={"x": x})
        f = sp.lambdify(x, expr, "numpy")

        xs = np.linspace(a, b, 501)
        ys = np.asarray(f(xs), dtype=float)

        if ys.ndim == 0:
            ys = np.full(xs.shape, ys.item(), dtype=float)

        # Titles
        title = Text("Surface of Revolution", font_size=40)
        title.to_edge(UP)

        formula = Text("f(x) = " + equation, font_size=32)
        formula.set_max_width(12).next_to(title, DOWN)

        left_title = Text("2D Function", font_size=30)
        left_title.move_to(LEFT * 3.5 + UP * 2)

        right_title = Text("3D Surface", font_size=30)
        right_title.move_to(RIGHT * 3.5 + UP * 2)

        divider = Line(UP * 2.2, DOWN * 2.8, color=GREY)

        self.add(title, formula, left_title, right_title, divider)

        # 2D graph bounds
        xmin = min(a, 0)
        xmax = max(b, 0)

        ymin = min(float(np.min(ys)), 0)
        ymax = max(float(np.max(ys)), 0)

        if ymin == ymax:
            ymax += 1

        # 2D graph draw
        axes = Axes(
            x_range=(xmin, xmax, (xmax - xmin) / 5),
            y_range=(ymin, ymax, (ymax - ymin) / 4),
            width=5.3,
            height=3.3
        )

        axes.move_to(LEFT * 3.5 + DOWN * 0.5)
        axes.add_coordinate_labels(font_size=18, num_decimal_places=2)

        graph = axes.get_graph(
            lambda t: np.interp(t, xs, ys),
            x_range=(a, b, (b - a) / 100),
            color=YELLOW
        )

        self.play(ShowCreation(axes), ShowCreation(graph))

        # 3D setup
        graph_position = RIGHT * 3.5 + DOWN * 0.5
        rotation = rotation_matrix(25 * DEG, RIGHT)

        if axis == "X-axis":
            rotation_axis = RIGHT
            center = np.array([(xmin + xmax) / 2, 0, 0])

            x_size = max(xmax - xmin, 0.1)
            radius = max(abs(ys))
            diameter = max(2 * radius, 0.1)

            screen_scale = np.array([
                4.0 / x_size,
                2.8 / diameter,
                2.8 / diameter
            ])

            x_min = xmin - 0.1 * x_size
            x_max = xmax + 0.1 * x_size
            y_min = -radius - 0.1 * diameter
            y_max = radius + 0.1 * diameter
            z_min = -radius - 0.1 * diameter
            z_max = radius + 0.1 * diameter

        else:
            rotation_axis = rotation @ UP
            center = np.array([0, (ymin + ymax) / 2, 0])

            y_size = max(ymax - ymin, 0.1)
            radius = max(abs(xs))
            diameter = max(2 * radius, 0.1)

            screen_scale = np.array([
                2.8 / diameter,
                4.0 / y_size,
                2.8 / diameter
            ])

            x_min = -radius - 0.1 * diameter
            x_max = radius + 0.1 * diameter
            y_min = ymin - 0.1 * y_size
            y_max = ymax + 0.1 * y_size
            z_min = -radius - 0.1 * diameter
            z_max = radius + 0.1 * diameter

        def project(position):
            shifted = (position - center) * screen_scale
            return graph_position + rotation @ shifted

        # Surface coordinates
        def point(t, theta):
            y = np.interp(t, xs, ys)

            if axis == "X-axis":
                position = np.array([
                    t,
                    y * np.cos(theta),
                    y * np.sin(theta)
                ])
            else:
                position = np.array([
                    t * np.cos(theta),
                    y,
                    -t * np.sin(theta)
                ])

            return project(position)

        # Draw plane
        plane = Polygon(
            project(np.array([x_min, 0, z_min])),
            project(np.array([x_max, 0, z_min])),
            project(np.array([x_max, 0, z_max])),
            project(np.array([x_min, 0, z_max])),
            fill_color=GREY,
            fill_opacity=0.15,
            stroke_width=0
        )

        # 3D axes
        x_axis = Line(
            project(np.array([x_min, 0, 0])),
            project(np.array([x_max, 0, 0])),
            color=RED
        )

        y_axis = Line(
            project(np.array([0, y_min, 0])),
            project(np.array([0, y_max, 0])),
            color=GREEN
        )

        z_axis = Line(
            project(np.array([0, 0, z_min])),
            project(np.array([0, 0, z_max])),
            color=BLUE
        )

        x_label = Text("x", font_size=24).set_color(RED)
        y_label = Text("y", font_size=24).set_color(GREEN)
        z_label = Text("z", font_size=24).set_color(BLUE)

        x_label.next_to(x_axis.get_end(), RIGHT, buff=0.1)
        y_label.next_to(y_axis.get_end(), UP, buff=0.1)
        z_label.next_to(z_axis.get_end(), DOWN, buff=0.1)

        self.play(
            FadeIn(plane),
            ShowCreation(x_axis),
            ShowCreation(y_axis),
            ShowCreation(z_axis),
            Write(x_label),
            Write(y_label),
            Write(z_label)
        )

        # Curve before rotation
        curve = ParametricCurve(
            lambda t: point(t, 0),
            t_range=(a, b, (b - a) / 200),
            color=YELLOW
        )

        self.play(ShowCreation(curve))

        caption = Text(
            "Rotating around the " + axis,
            font_size=26
        ).to_edge(DOWN)

        self.play(Write(caption))

        # Draw3D surface
        surface = ParametricSurface(
            point,
            u_range=(a, b),
            v_range=(0, TAU),
            resolution=(80, 80),
            color=BLUE,
            opacity=0.65
        )

        #  Rotation
        self.play(
            ShowCreation(surface),
            Rotate(
                curve,
                angle=TAU,
                axis=rotation_axis,
                about_point=graph_position
            ),
            run_time=6,
            rate_func=linear
        )

        # Mesh
        mesh = SurfaceMesh(surface, resolution=(15, 15))
        mesh.set_stroke(BLUE_E, width=1, opacity=0.6)

        self.play(ShowCreation(mesh), run_time=1)

        end = Text(
            "Full 360 degree rotation",
            font_size=26
        ).to_edge(DOWN)

        self.play(Transform(caption, end))
        self.wait(3)
