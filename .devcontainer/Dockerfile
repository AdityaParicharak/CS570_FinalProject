# Get a stable docker image with ros2 installed
FROM osrf/ros:kilted-desktop-full

ENV DEBIAN_FRONTEND=noninteractive

# Install common tools, FFmpeg, and ROS 2 OpenCV bridge
RUN apt-get update && apt-get install -y \
    build-essential \
    python3-pip \
    python3-colcon-common-extensions \
    git \
    ffmpeg \
    ros-kilted-cv-bridge \
    && apt-get autoremove -y \
    && apt-get clean -y \
    && rm -rf /var/lib/apt/lists/*

# Install Ultralytics YOLO and keep NumPy < 2 for cv_bridge compatibility
RUN pip3 install --no-cache-dir --break-system-packages --ignore-installed --root-user-action=ignore \
    ultralytics \
    "numpy<2" \
    opencv-python-headless

# Append ROS 2 setup to /etc/bash.bashrc for all users
RUN echo "source /opt/ros/kilted/setup.bash" >> /etc/bash.bashrc

CMD ["bash"]