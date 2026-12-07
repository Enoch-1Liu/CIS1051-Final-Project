
from pathlib import Path
import os
import subprocess
import time
import re
import streamlit as st
import sympy as sp
import numpy as np
from sympy.parsing.sympy_parser import parse_expr

st.set_page_config(layout="wide")
st.title("Surface of Revolution Visualizer")

x = sp.Symbol("x", real=True)

# Get inputs
equation = st.text_input("Enter f(x)", "sin(x)+2")

left, right = st.columns(2)

min_input = left.text_input("X Min", "0")
max_input = right.text_input("X Max", "6")

axis = st.selectbox("Axis of Rotation", ["X-axis", "Y-axis"])

# Check bounds
try:
    a = float(min_input)
    b = float(max_input)

    if not np.isfinite(a) or not np.isfinite(b):
        raise ValueError()

except ValueError:
    st.error("Enter valid numerical boundaries.")
    st.stop()

if a >= b:
    st.error("X Min must be less than X Max.")
    st.stop()

# Allowed inputs
math_func = {
    "x": x,
    "pi": sp.pi,
    "e": sp.E,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "sqrt": sp.sqrt,
    "exp": sp.exp,
    "log": sp.log,
    "ln": sp.log,
    "abs": lambda value: sp.Abs(value, evaluate=False)
}

operations = {
    "__builtins__": {},
    "Integer": sp.Integer,
    "Float": sp.Float,
    "Rational": sp.Rational,
    "Add": sp.Add,
    "Mul": sp.Mul,
    "Pow": sp.Pow
}

# Check if continuous
def check(expr):
    if expr.has(sp.zoo, sp.oo, -sp.oo, sp.nan):
        raise ValueError("Undefined function.")

    interval = sp.Interval(a, b)
    domain = sp.calculus.util.continuous_domain(expr, x, interval)

    if interval.is_subset(domain) is not True:
        raise ValueError("Function is not continuous in this interval.")

# Read the equation
def read(equation):
    pattern = (
        r"\s+|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
        r"(?:[eE][+-]?[0-9]+)?|[A-Za-z]+|[()+*/^-]"
    )

    if not re.fullmatch("(?:" + pattern + ")+", equation) or "//" in equation:
        raise ValueError("Unsupported equation.")

    for token in re.findall(pattern, equation):
        if token.isalpha() and token not in math_func:
            raise ValueError("Unsupported name: " + token)

    expr = parse_expr(
        equation.replace("^", "**").strip(),
        local_dict=math_func,
        global_dict=operations,
        evaluate=False
    )

    if not isinstance(expr, sp.Expr):
        raise ValueError("Enter a mathematical function.")

    # Check for errors
    for part in sp.postorder_traversal(expr):
        if isinstance(part, sp.Pow) and part.exp.is_negative:
            check(1 / part.base)

        if isinstance(part, (sp.Pow, sp.Function)):
            check(part)

    check(expr)

    return expr.doit()

# Evaluate the function
try:
    expr = read(equation)
    f = sp.lambdify(x, expr, "numpy")

    xs = np.linspace(a, b, 2001)
    ys = np.asarray(f(xs), dtype=complex)

    # constant functions
    if ys.ndim == 0:
        ys = np.full(xs.shape, ys.item(), dtype=complex)

    for y in ys:
        if not np.isfinite(y):
            raise ValueError("Function must be finite.")

        if abs(y.imag) > 0.000000001:
            raise ValueError("Function must be real.")

    ys = ys.real

except Exception as error:
    st.error(f"Invalid equation: {error}")
    st.stop()

st.latex("f(x)=" + sp.latex(expr))

left, right = st.columns(2)

if axis == "X-axis":
    radius = abs(ys)
    values = np.pi * ys**2

    left.latex(r"V=\pi\int_a^b[f(x)]^2\,dx")
    right.latex(r"S=2\pi\int_a^b|f(x)|\sqrt{1+[f'(x)]^2}\,dx")

else:
    radius = abs(xs)
    values = 2 * np.pi * abs(xs * ys)

    left.latex(r"V=2\pi\int_a^b|xf(x)|\,dx")
    right.latex(r"S=2\pi\int_a^b|x|\sqrt{1+[f'(x)]^2}\,dx")

if axis == "Y-axis" and a < 0 < b:
    st.warning("Choose bounds on one side of zero for Y-axis calculations.")

else:
    volume = 0
    area = 0

    # Integration, not including end caps for surface area
    for i in range(len(xs) - 1):
        dx = xs[i+1] - xs[i]
        dy = ys[i+1] - ys[i]

        volume += (values[i] + values[i+1]) * dx / 2

        length = np.sqrt(dx**2 + dy**2)

        area += np.pi * (radius[i] + radius[i+1]) * length

    left.metric("Volume", f"{volume:.4f} units^3")
    right.metric("Curved Surface Area", f"{area:.4f} units^2")

    st.caption("Estimated Results, end caps not included for surface area.")

# Make Video
if st.button("Generate animation"):
    folder = Path(__file__).resolve().parent

    env = os.environ.copy()

    env["EQUATION_STR"] = str(expr)
    env["X_MIN"] = str(a)
    env["X_MAX"] = str(b)
    env["AXIS"] = axis

    start = time.time()

    command = [
        "manimgl", str(folder / "surface_graph.py"),
        "SurfaceScene", "-w", "-l",
        "--video_dir", str(folder / "videos")
    ]

    try:
        with st.spinner("Generating animation..."):
            result = subprocess.run(
                command, env=env, cwd=folder,
                capture_output=True, text=True
            )

        # Find videos
        videos = []

        for p in folder.rglob("SurfaceScene*.mp4"):
            if p.stat().st_mtime >= start - 1:
                videos.append(p)

        if result.returncode == 0 and videos:
            latest_video = max(videos, key=lambda p: p.stat().st_mtime)
            st.video(str(latest_video))

        else:
            st.error("Unable to generate animation.")
            st.code(result.stderr + result.stdout)

    except Exception as error:
        st.error(str(error))
