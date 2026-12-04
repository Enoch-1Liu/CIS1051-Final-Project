# Single-file 3D upgrade. The original dynamic_plot.py handles 2D and matrix modes.
from pathlib import Path
import os
import subprocess
import time

"""Shared equation parsing and evaluation for the 3D preview and animation."""
import ast
import numpy as np
import sympy as sp

x, y = sp.symbols('x y', real=True)
FUNCTIONS = {'sin': sp.sin, 'cos': sp.cos, 'tan': sp.tan,
             'sqrt': sp.sqrt, 'exp': sp.exp, 'log': sp.log,
             'ln': sp.log, 'abs': sp.Abs}
NAMES = {'x': x, 'y': y, 'pi': sp.pi, 'e': sp.E}


def parse_equation(text):
    # Interpret only mathematical operations, not arbitrary Python code.
    text = text.strip()
    if text.startswith('z=') or text.startswith('z ='):
        text = text.split('=', 1)[1].strip()
    if len(text) > 250:
        raise ValueError('Equation is too long.')
    tree = ast.parse(text.replace('^', '**'), mode='eval')
    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError('Equation is too complicated.')

    def convert(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if abs(node.value) > 1e6:
                raise ValueError('Number is too large.')
            return sp.sympify(node.value)
        if isinstance(node, ast.Name) and node.id in NAMES:
            return NAMES[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = convert(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp):
            a, b = convert(node.left), convert(node.right)
            if isinstance(node.op, ast.Add): return sp.Add(a, b, evaluate=False)
            if isinstance(node.op, ast.Sub): return sp.Add(a, -b, evaluate=False)
            if isinstance(node.op, ast.Mult): return sp.Mul(a, b, evaluate=False)
            if isinstance(node.op, ast.Div): return sp.Mul(a, sp.Pow(b, -1, evaluate=False), evaluate=False)
            if isinstance(node.op, ast.Pow): return sp.Pow(a, b, evaluate=False)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FUNCTIONS and len(node.args) == 1 and not node.keywords:
                return FUNCTIONS[node.func.id](convert(node.args[0]), evaluate=False)
        raise ValueError('Use x, y, numbers, supported functions and explicit multiplication (*).')

    expr = convert(tree.body)
    return expr, sp.lambdify((x, y), expr, modules='numpy', cse=False)


def sample_surface(fn, domain, resolution):
    values = np.linspace(-domain, domain, resolution)
    X, Y = np.meshgrid(values, values)
    with np.errstate(all='ignore'):
        raw = np.asarray(fn(X, Y))
        if np.iscomplexobj(raw):
            raw = np.where(np.abs(raw.imag) < 1e-10, raw.real, np.nan)
        Z = np.broadcast_to(raw.astype(float), X.shape).copy()
    Z[~np.isfinite(Z)] = np.nan
    return X, Y, Z


# ManimGL imports this file in a separate process to render the 3D scene.
if os.environ.get("RENDER_3D_SCENE") == "1":
    from manimlib import ThreeDScene, ThreeDAxes, ParametricSurface, BLUE, ShowCreation, FadeIn

    class Equation3DScene(ThreeDScene):
        def construct(self):
            text = os.environ.get('EQUATION_3D', 'sin(x)*cos(y)')
            domain = float(os.environ.get('DOMAIN_3D', '5'))
            resolution = int(os.environ.get('RESOLUTION_3D', '40'))
            expr, fn = parse_equation(text)
            X, Y, Z = sample_surface(fn, domain, resolution)
            if not np.isfinite(Z).all():
                raise ValueError('ManimGL requires finite real heights throughout the sampled grid.')
            z_bound = max(1.0, float(np.max(np.abs(Z))) * 1.1)
            axes = ThreeDAxes(
                x_range=(-domain, domain, domain / 2),
                y_range=(-domain, domain, domain / 2),
                z_range=(-z_bound, z_bound, z_bound / 2),
                width=6, height=6, depth=4,
            )

            def point(u, v):
                with np.errstate(all='ignore'):
                    z = float(fn(np.float64(u), np.float64(v)))
                if not np.isfinite(z):
                    raise ValueError('Surface contains an undefined height.')
                return axes.c2p(u, v, z)

            surface = ParametricSurface(
                point, u_range=(-domain, domain), v_range=(-domain, domain),
                resolution=(resolution, resolution), color=BLUE,
            )
            self.camera.frame.reorient(-40, 65)
            self.play(ShowCreation(axes))
            self.play(FadeIn(surface), run_time=2)
            self.play(self.camera.frame.animate.reorient(140, 65), run_time=7)
            self.wait(1)

else:
    import streamlit as st

    st.title("Manim Math Visualizer")

    mode = st.selectbox("Mode", ["2D Equation", "2x2 Matrix", "3D Equation"])

    scene_name = "EquationScene"
    valid = True
    env = os.environ.copy()
    env.pop("RENDER_3D_SCENE", None)

    if mode == "2D Equation":
        scene_name = "EquationScene"
        expr_text = st.text_input("Enter f(x)", value="15*sin(x)")
        x = sp.Symbol("x")

        try:
            expr = sp.sympify(
                expr_text,
                locals={
                    "sin": sp.sin,
                    "cos": sp.cos,
                    "tan": sp.tan,
                    "exp": sp.exp,
                    "sqrt": sp.sqrt,
                    "log": sp.log,
                    "ln": sp.log,
                    "abs": sp.Abs,
                    "pi": sp.pi,
                    "e": sp.E,
                },
            )
            _ = sp.lambdify(x, expr, modules=["numpy"])
        except Exception as err:
            st.error(f"Invalid equation: {err}")
            valid = False

        col_x1, col_x2 = st.columns(2)
        with col_x1:
            x_min = st.number_input("X Min", value=-5.0, step=1.0)
        with col_x2:
            x_max = st.number_input("X Max", value=5.0, step=1.0)

        if x_min >= x_max:
            st.error("X Min must be smaller than X Max.")
            valid = False

        auto_y = st.checkbox("Auto-fit Y axis", value=True)
        y_max_input = st.number_input(
            "Custom ±Y range (used if Auto-fit is off)",
            min_value=1.0,
            max_value=500.0,
            value=20.0,
            step=1.0,
        )

        env["EQUATION_STR"] = expr_text
        env["X_MIN"] = str(x_min)
        env["X_MAX"] = str(x_max)
        if not auto_y:
            env["Y_MAX"] = str(y_max_input)
        else:
            env.pop("Y_MAX", None)

    elif mode == "3D Equation":
        scene_name = "Equation3DScene"
        expr_text = st.text_input("Enter f(x,y)", value="sin(x)*cos(y)")
        st.caption("Use explicit multiplication (*), e.g. x**2 + y**2.")
        domain = st.slider("Domain size", 1, 10, 5)
        resolution = st.slider("Resolution", 20, 60, 40)
        try:
            expr, fn = parse_equation(expr_text)
            X, Y, Z = sample_surface(fn, domain, resolution)
            if not np.isfinite(Z).all():
                raise ValueError("Choose an equation with finite real heights throughout the sampled domain.")
            st.latex("z=" + sp.latex(expr))
        except Exception as err:
            st.error(f"Invalid equation: {err}")
            valid = False
        env.update(EQUATION_3D=expr_text, DOMAIN_3D=str(domain),
                   RESOLUTION_3D=str(resolution), RENDER_3D_SCENE="1")
        st.caption("Render Video creates a rotating ManimGL animation.")

    else:
        scene_name = "MatrixScene"
        st.caption("Matrix A = [[a, b], [c, d]] — column 1 is where i-hat lands; column 2 is where j-hat lands.")
        r1_c1, r1_c2 = st.columns(2)
        with r1_c1:
            mat_a = st.number_input("a (x of i-hat)", value=2.0, step=0.5)
        with r1_c2:
            mat_b = st.number_input("b (x of j-hat)", value=1.0, step=0.5)

        r2_c1, r2_c2 = st.columns(2)
        with r2_c1:
            mat_c = st.number_input("c (y of i-hat)", value=0.0, step=0.5)
        with r2_c2:
            mat_d = st.number_input("d (y of j-hat)", value=2.0, step=0.5)

        det = mat_a * mat_d - mat_b * mat_c
        st.info(f"Determinant $\\det(A) = {det:g}$ (area scale factor of the unit square)")

        env["MAT_A"] = str(mat_a)
        env["MAT_B"] = str(mat_b)
        env["MAT_C"] = str(mat_c)
        env["MAT_D"] = str(mat_d)


    def find_latest_mp4(prefix: str, start_time: float) -> Path | None:
        project_root = Path(__file__).resolve().parent
        candidates = [
            p for p in project_root.rglob(f"{prefix}*.mp4")
            if p.stat().st_mtime >= start_time - 1.0
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda p: p.stat().st_mtime)


    if st.button("Render Video") and valid:
        start_time = time.time()
        scene_file = Path(__file__).resolve() if mode == "3D Equation" else Path(__file__).resolve().parent / "dynamic_plot.py"
        cmd = ["manimgl", str(scene_file), scene_name, "-w"]

        with st.spinner(f"Rendering {scene_name} with manimgl..."):
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)

        if result.returncode != 0:
            st.error("Render failed:")
            if result.stderr:
                st.code(result.stderr, language="text")
            if result.stdout:
                st.code(result.stdout, language="text")
        else:
            video_path = find_latest_mp4(scene_name, start_time)
            if video_path and video_path.exists():
                st.video(str(video_path))
            else:
                st.warning(f"Command finished, but no {scene_name} .mp4 file was found under the project folder.")
                if result.stdout:
                    st.code(result.stdout, language="text")