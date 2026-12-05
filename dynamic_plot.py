import os
import re
from manimlib import *
import numpy as np
import sympy as sp

#Defines x and y as symbolic variables for sympy to use in parsing the equation
x, y = sp.symbols("x y")

# Maps mathematical function names to their corresponding sympy functions for parsing and evaluation.
ALLOWED_LOCALS = {
    "x": x,
    "y": y,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "asin": sp.asin,
    "acos": sp.acos,
    "atan": sp.atan,
    "exp": sp.exp,
    "sqrt": sp.sqrt,
    "log": sp.log,
    "ln": sp.log,
    "abs": sp.Abs,
    "pi": sp.pi,
    "e": sp.E,
}

from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

#Allows for implicit multiplication and conversion of ^ for exponentiation
TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

#Converts the user's equation into a symbolic math expression
def parse_math_expr(raw: str):
    s = raw.strip()
    # Removes any leading "y="if it is included in the equation
    if "=" in s:
        parts = s.split("=")
        if len(parts) == 2 and parts[0].strip().lower() == "y":
            s = parts[1].strip()
    # Parse equation using sympy's parse_expr with the allowed functions and transformations.
    return parse_expr(s, local_dict=ALLOWED_LOCALS, transformations=TRANSFORMS)


#Calculates the appropriate y-bounds based on the function values.
def compute_y_bounds(fn, x_min=-5.0, x_max=5.0, min_bound=5.0, max_bound=100.0):
    """Auto-scale symmetric y-bounds using the 95th percentile so asymptotes don't blow up the scale."""
    #Generate 1000 evenly spaced x-values between x_min and x_max, then evaluate the function at those points.
    xs = np.linspace(x_min, x_max, 1000)
    # Evaluate the function at each x-value, while suppressing numpy warnings
    with np.errstate(all="ignore"):
        ys = np.asarray(fn(xs), dtype=float)

    #Assign the same y-value to every x value if the function is constant
    if ys.ndim == 0:
        ys = np.full_like(xs, float(ys))

    #Remove value that are infinite or undefined/NaN, take absolute values
    finite_abs = np.abs(ys[np.isfinite(ys)])
    # Return default boudnds if there are no finite y-values
    if finite_abs.size == 0:
        return -min_bound, min_bound, max(1.0, min_bound / 5.0)

    #Use 95th percentile of the absolute values to determine a peak value, then scale it up by 15% to set the y-bounds. The bounds are clipped to be within min_bound and max_bound, and the step size is calculated as 1/5 of the bound.
    peak = float(np.percentile(finite_abs, 95))
    bound = float(np.clip(peak * 1.15, min_bound, max_bound))
    step = max(1.0, round(bound / 5.0, 1))
    return -bound, bound, step


#Construct a graph in seperate segments to avoid drawing lines across discontinuities or asymptotes.
def build_segmented_curve(axes, fn, x_min=-5.0, x_max=5.0, y_limit=5.0, n=600):
    #Generate n evenly spaced x-values between x_min and x_max, then evaluate the function at those points.
    xs = np.linspace(x_min, x_max, n)
    with np.errstate(all="ignore"):
        ys = np.asarray(fn(xs), dtype=float)

    if ys.ndim == 0:
        ys = np.full_like(xs, float(ys))

    #Replace any y-values that are not finite or exceed the y_limit with NaN to prevent drawing lines across discontinuities or asymptotes.
    ys = np.where(np.isfinite(ys) & (np.abs(ys) <= y_limit * 1.5), ys, np.nan)

    #Create a group for the curve segments and a list for the current segment points.
    group = VGroup()
    current_pts = []

    #Iterate through each x and y coordinate pair while indexing.
    for i, (xv, yv) in enumerate(zip(xs, ys)):
        #End current segment if the y-value is NaN or exceeds the y_limit, and start a new segment.
        if np.isnan(yv) or abs(yv) > y_limit:
            #At least two points are needed to create a line segment
            if len(current_pts) >= 2:
                seg = VMobject(color=BLUE_C, stroke_width=3)
                seg.set_points_as_corners(current_pts)
                group.add(seg)
            current_pts = []
            continue

        #Split the curve when there is a large jump in consecutive y-values
        if i > 0 and np.isfinite(ys[i - 1]) and abs(yv - ys[i - 1]) > y_limit:
            if len(current_pts) >= 2:
                seg = VMobject(color=BLUE_C, stroke_width=3)
                seg.set_points_as_corners(current_pts)
                group.add(seg)
            current_pts = []

        #Convert mathematical coordinates to scene coordinates and add the point to the current segment.
        current_pts.append(axes.c2p(float(xv), float(yv)))

    #Add remaining curve segments after the loop finishes
    if len(current_pts) >= 2:
        seg = VMobject(color=BLUE_C, stroke_width=3)
        seg.set_points_as_corners(current_pts)
        group.add(seg)

    return group


#ManimGL imports this file in a separate process to render the 2D scene.
class EquationScene(Scene):
    def construct(self):
        #Retrieve the equation passed from Streamlit interface
        raw_str = os.environ.get("EQUATION_STR", "15*sin(x)")
        expr = parse_math_expr(raw_str)

        #Attempt to solve for y if the expression contains y
        if expr.has(y):
            sols = sp.solve(expr, y)
            if sols and not sols[0].has(y):
                #Convert the symbolic solution to a numerical function using Numpy
                fn = sp.lambdify(x, sols[0], modules=["numpy"])
            else:
                msg = Text("Enter an explicit expression in x (e.g., 15*sin(x))", font_size=24, color=RED)
                self.play(Write(msg))
                self.wait(2)
                return
        else:
            fn = sp.lambdify(x, expr, modules=["numpy"])

        #Retrieve the min and max x-values from the environment variables, entered by the user
        x_min = float(os.environ.get("X_MIN", "-5.0"))
        x_max = float(os.environ.get("X_MAX", "5.0"))
        #Reset the domain to default values if the user entered invalid bounds
        if x_min >= x_max:
            x_min, x_max = -5.0, 5.0

        #Determine spacing between ticks based on width of the domain
        x_span = x_max - x_min
        x_step = max(1.0, round(x_span / 10.0, 1))

        #Determine whether to use manual auto y-axis scaling
        manual_y = os.environ.get("Y_MAX", "").strip()
        if manual_y:
            y_bound = max(0.5, float(manual_y))
            y_min, y_max = -y_bound, y_bound
            y_step = max(0.5, round(y_bound / 5.0, 1))
        else:
            y_min, y_max, y_step = compute_y_bounds(fn, x_min=x_min, x_max=x_max)

        #Construct the coordinate axes using the already calculatd bounds and tick spacing
        axes = Axes(
            x_range=(x_min, x_max, x_step),
            y_range=(y_min, y_max, y_step),
            width=8,
            height=5,
            axis_config={"include_tip": False},
        )
        #Display the equation and the x/y bounds as a label at the top of the scene
        label = Text(
            f"y = {raw_str}   x in [{x_min:g}, {x_max:g}], y in [{-y_max:g}, {y_max:g}]",
            font_size=20,
            color=YELLOW,
        ).to_edge(UP)
        #Generate curve using numerical function and selectd axis bounds
        graph = build_segmented_curve(axes, fn, x_min=x_min, x_max=x_max, y_limit=y_max)

        #Animate coordinate axes and label before drawing the graph
        self.play(ShowCreation(axes), Write(label))
        self.play(ShowCreation(graph), run_time=2.0)
        self.wait(1.0)

#ManimGl scene demonstrating 2x2 linear transformations
class MatrixScene(Scene):
    def construct(self):
        #Retrieve the matrix entries from the environment variables, entered by the user
        a = float(os.environ.get("MAT_A", "2.0"))
        b = float(os.environ.get("MAT_B", "1.0"))
        c = float(os.environ.get("MAT_C", "0.0"))
        d = float(os.environ.get("MAT_D", "2.0"))

        #calculate determinant of matrix
        det = a * d - b * c

        #Construct original coordinate plane before applying linear transformation
        plane = NumberPlane(
            x_range=(-6, 6, 1),
            y_range=(-6, 6, 1),
            width=9,
            height=6,
        ).shift(DOWN * 0.25)

        # Standard basis vectors: i_hat = (1, 0), j_hat = (0, 1)
        i_hat = Arrow(
            plane.c2p(0, 0),
            plane.c2p(1, 0),
            buff=0,
            color=GREEN_C,
            stroke_width=5,
        )
        j_hat = Arrow(
            plane.c2p(0, 0),
            plane.c2p(0, 1),
            buff=0,
            color=RED_C,
            stroke_width=5,
        )

        # Unit square showing area scaling via |det(A)|
        unit_square = Polygon(
            plane.c2p(0, 0),
            plane.c2p(1, 0),
            plane.c2p(1, 1),
            plane.c2p(0, 1),
            color=YELLOW,
            fill_color=YELLOW,
            fill_opacity=0.2,
            stroke_width=2.5,
        )

        #Display the matrix and its determinant as a header, and provide a legend for the basis vectors.
        header = Text(
            f"A = [[{a:g}, {b:g}], [{c:g}, {d:g}]]   |   det(A) = {det:g}",
            font_size=24,
            color=YELLOW,
        ).to_edge(UP)

        #Explain which basis vector corresponds to which column of the matrix, and their colors.
        legend = Text(
            "i-hat (green) -> col 1   |   j-hat (red) -> col 2",
            font_size=20,
            color=GREY_A,
        ).next_to(header, DOWN, buff=0.12)

        #Displays coordinate plane, basis vectors, and unit square before applying the linear transformation.
        self.play(
            ShowCreation(plane),
            Write(header),
            FadeIn(legend),
        )
        self.play(
            GrowArrow(i_hat),
            GrowArrow(j_hat),
            ShowCreation(unit_square),
            run_time=1.2,
        )
        self.wait(0.8)

        # Compute transformed endpoints in plane coordinates
        new_i_end = plane.c2p(a, c)
        new_j_end = plane.c2p(b, d)
        origin_pt = plane.c2p(0, 0)

        target_i = Arrow(origin_pt, new_i_end, buff=0, color=GREEN_C, stroke_width=5)
        target_j = Arrow(origin_pt, new_j_end, buff=0, color=RED_C, stroke_width=5)
        #Construct transformed unit square using the linear transformation defined by the matrix A.
        target_square = Polygon(
            origin_pt,
            new_i_end,
            plane.c2p(a + b, c + d),
            new_j_end,
            color=YELLOW,
            fill_color=YELLOW,
            fill_opacity=0.2,
            stroke_width=2.5,
        )

        # Deform grid lines smoothly by applying the linear map (x, y) -> (ax + by, cx + dy)
        target_plane = plane.copy()
        #Iterate through grpahical objects that make up coordinate plane
        for mob in target_plane.get_family():
            if isinstance(mob, VMobject) and mob is not target_plane:
                #Retrieve the points that define the current graphical object
                pts = mob.get_points()
                if len(pts) > 0:
                    transformed_pts = []
                    for pt in pts:
                        #Convert ManimGL scene points back into mathematical coordinates
                        x_val, y_val = plane.p2c(pt)[:2]
                        #Apply matrix-vector multiplication to calculate new coordinates
                        nx = a * x_val + b * y_val
                        ny = c * x_val + d * y_val
                        #Convert transformed coordinates back into scene points
                        transformed_pts.append(plane.c2p(nx, ny))
                    #Upload copied grid object with transformed points
                    mob.set_points(np.array(transformed_pts))

        #Animate the transformation of the coordinate plane, basis vectors, and unit square to their new positions defined by the linear transformation.
        self.play(
            Transform(plane, target_plane),
            Transform(i_hat, target_i),
            Transform(j_hat, target_j),
            Transform(unit_square, target_square),
            run_time=2.5,
        )
        self.wait(1.5)