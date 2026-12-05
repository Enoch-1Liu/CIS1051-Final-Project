from pathlib import Path
import os
import subprocess
import time
import streamlit as st
import sympy as sp
import numpy as np
import plotly.graph_objects as go

#creates an interactive 3D plot of a mathematical function using Streamlit and Plotly. The user can select from predefined functions (Paraboloid, Saddle, Wave, Gaussian), adjust the domain size and resolution, and visualize the resulting surface plot. The code also includes functionality for rendering videos of 2D equations or 2x2 matrices using ManimGL, with error handling and feedback for the user.
def show_3d():
    st.subheader("Interactive 3D Equation")
    function = st.selectbox("Surface", ["Paraboloid", "Saddle", "Wave", "Gaussian"])
    domain = st.slider("Domain size", 1, 10, 5)
    resolution = st.slider("Resolution", 20, 150, 80)
    #Generates evenly spaced coordinates along the x and y axes
    x = np.linspace(-domain, domain, resolution)
    y = np.linspace(-domain, domain, resolution)
    #Combine the x and y coordinates into a grid of all possible coordinate points
    X, Y = np.meshgrid(x, y)

#calculates the z-coordinate at each point based on th equation selected by the user
    if function == "Paraboloid":
        Z = X**2 + Y**2
        formula = r"z=x^2+y^2"
    elif function == "Saddle":
        Z = X**2 - Y**2
        formula = r"z=x^2-y^2"
    elif function == "Wave":
        Z = np.sin(X) * np.cos(Y)
        formula = r"z=\sin(x)\cos(y)"
    else:
        Z = np.exp(-(X**2 + Y**2))
        formula = r"z=e^{-(x^2+y^2)}"

#The below code will display the equation selected by the user in LaTeX format
    st.latex(formula)
    #Uses the three x, y, z coordinates to create a 3D surface using Plotly
    fig = go.Figure(data=[go.Surface(x=X, y=Y, z=Z, colorscale="Viridis")])
    #Sets the dimensions of the graph and labels the respetive axes
    fig.update_layout(height=600, scene=dict(xaxis_title="x", yaxis_title="y", zaxis_title="z"))
    #Displays an interactive Plotly graph in StreamLit
    st.plotly_chart(fig)
    st.caption("Drag to rotate; scroll to zoom.")



st.title("Manim Math Visualizer")

mode = st.selectbox("Mode", ["2D Equation", "2x2 Matrix", "3D Equation"])

#Run the 3D visualization seperately as it does not require ManimGL
if mode == "3D Equation":
    show_3d()
    st.stop()

scene_name = "EquationScene"
#Keeps track of whether the user input is valid for rendering the video
valid = True
#Copies the current environment variables to be used when running the ManimGL command
env = os.environ.copy()

if mode == "2D Equation":
    scene_name = "EquationScene"
    expr_text = st.text_input("Enter f(x)", value="15*sin(x)")
    #Defines x as a symbolic variable for sympy to use in parsing the equation
    x = sp.Symbol("x")

    #Tries to parse or interpret the user input as a valid mathematical expression using sympy, then attempts to make a numerical function using Lambdify. If either fails, error is displayed and valid is set to False.
    try:
        #Converts from a string to a sympy expression
        expr = sp.sympify(
            expr_text,
            #Map common function names to their sympy equivalents for parsing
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
        #Check whether the expression can be converted to a numerical function using numpy.
        _ = sp.lambdify(x, expr, modules=["numpy"])
    #Display an error and prevent rendering if the equation processing fails
    except Exception as err:
        st.error(f"Invalid equation: {err}")
        valid = False

    #Create two columns for entering min and max x values for the 2D plot
    col_x1, col_x2 = st.columns(2)
    with col_x1:
        x_min = st.number_input("X Min", value=-5.0, step=1.0)
    with col_x2:
        x_max = st.number_input("X Max", value=5.0, step=1.0)

    #Ensures that lower bound is less than the upper bound x-value.
    if x_min >= x_max:
        st.error("X Min must be smaller than X Max.")
        valid = False

    #Gives the user the option to choose between auto-scaling the y-axis or manually setting a range.
    auto_y = st.checkbox("Auto-fit Y axis", value=True)
    y_max_input = st.number_input(
        "Custom ±Y range (used if Auto-fit is off)",
        min_value=1.0,
        max_value=500.0,
        value=20.0,
        step=1.0,
    )

    #Stores the equation and x/y bounds in the environment variables to be used when running the ManimGL command.
    env["EQUATION_STR"] = expr_text
    env["X_MIN"] = str(x_min)
    env["X_MAX"] = str(x_max)
    #Only passes the y-axis range if auto-scaling is disabled; otherwise, it removes any existing Y_MAX variable from the environment.
    if not auto_y:
        env["Y_MAX"] = str(y_max_input)
    else:
        env.pop("Y_MAX", None)

else:
    scene_name = "MatrixScene"
    st.caption("Matrix A = [[a, b], [c, d]] — column 1 is where i-hat lands; column 2 is where j-hat lands.")
    #Collects the four entries of the 2x2 matrix from the user in two rows of two columns each.
    r1_c1, r1_c2 = st.columns(2)
    with r1_c1:
        mat_a = st.number_input("a (x of i-hat)", value=2.0, step=0.5)
    with r1_c2:
        mat_b = st.number_input("b (x of j-hat)", value=1.0, step=0.5)

    #Collect entries of the second row of the matrix
    r2_c1, r2_c2 = st.columns(2)
    with r2_c1:
        mat_c = st.number_input("c (y of i-hat)", value=0.0, step=0.5)
    with r2_c2:
        mat_d = st.number_input("d (y of j-hat)", value=2.0, step=0.5)

    #Calculates the determinant using ad-bc for area-scaling and orientation
    det = mat_a * mat_d - mat_b * mat_c
    st.info(f"Determinant $\\det(A) = {det:g}$ (area scale factor of the unit square)")

    #Pass the matrix entries to the environment variables for use in the ManimGL command.
    env["MAT_A"] = str(mat_a)
    env["MAT_B"] = str(mat_b)
    env["MAT_C"] = str(mat_c)
    env["MAT_D"] = str(mat_d)


#Find the most recently created video file for the selected animation
def find_latest_mp4(prefix: str, start_time: float) -> Path | None:
    #Locates directory containing current py file
    project_root = Path(__file__).resolve().parent
    #Searches for all .mp4 files in the project directory and its subdirectories that match the given prefix and were modified after the specified start time. Returns the most recently modified file or None if no matching files are found.
    candidates = [
        p for p in project_root.rglob(f"{prefix}*.mp4")
        if p.stat().st_mtime >= start_time - 1.0
    ]
    #Return None if no candidates or matching video files were found
    if not candidates:
        return None
    #Compare modification times of the candidate files and return the one with the latest timestamp
    return max(candidates, key=lambda p: p.stat().st_mtime)


#Only attempt to render the video if the user presses the button and the input is valid
if st.button("Render Video") and valid:
    #Record the current time to filter for newly created video files after the rendering process
    start_time = time.time()
    #Build the terminal command for rendering the appropriate scence using ManimGL.
    cmd = ["manimgl", str(Path(__file__).resolve().parent / "dynamic_plot.py"), scene_name, "-w"]

    with st.spinner(f"Rendering {scene_name} with manimgl..."):
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)

    #This checks if ManimGl finished rendering successfully.
    if result.returncode != 0:
        st.error("Render failed:")
        if result.stderr:
            st.code(result.stderr, language="text")
        if result.stdout:
            st.code(result.stdout, language="text")
    else:
        #Locates newly rendered video
        video_path = find_latest_mp4(scene_name, start_time)
        if video_path and video_path.exists():
            #Displays the video in the Streamlit app if it was found and exists
            st.video(str(video_path))
        else:
            st.warning(f"Command finished, but no {scene_name} .mp4 file was found under the project folder.")
            if result.stdout:
                st.code(result.stdout, language="text")