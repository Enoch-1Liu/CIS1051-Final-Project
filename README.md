# CIS1051-Final-Project
# Fourier Transform Visualization Using the ManimGL Library
Manim, used by 3Blue1Brown on Youtube to create mathematical visualizations, is a very useful tool to help visualize many mathematical functions, theorems, and more.

Here, we use the manim package to visualize the Fourier transform, a fundamental function in mathematics with strong properties and usage.

Please check out Documentation.ipynb, a Jupyter Notebook that explains our project and the math behind it in depth!

As an additional "side project," we also created a streamlit interface that accepts 2d, 3d, and matrix functions to be visualized using manim/plotly. This interface is not hosted on the internet, however it can be run locally by running the code on your computer. 

Fourier Transform Walkthrough (Part 1)
https://youtu.be/ECz5qeTp8z0 (Enoch)

Streamlit Interface and Dynamic Plot Walkthrough (Part 2)
https://youtu.be/10BFrLPQtog (Shivom)

Surface of Revolution Visualization Walkthrough (Part 3)
https://youtu.be/hHdcb1URAzs (Hussam)
## Explanation
1. 'fourier_viz.py' is the main manim project and visualizes the video we made, found under the 'videos' folder called 'fourier_winding.mp4'.
2. 'streamlit_test.py' is our original test project to create a streamlit interface, 'streamlit_3d_test_backup.py' (long name) is our final used code for the streamlit interface (yes it is final).
3. 'dynamic_plot.py' is the powerhouse behind our streamlit interface and runs the graphs.
4. 'surface_test.py' is a streamlit interface for the surface revolution where users can input a function, set bounds, choose axis of rotation, and approximate volume and surface area.
5. 'surface_graph.py' animates 2D and 3D graphs
6. 'Documentation.ipynb' is all the math behind 'fourier_viz.py' and explains in depth what the Fourier Transform is and what we did with it.
7. 'Guide.md' if you want to run the code by yourself!
   
