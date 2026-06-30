cmake_minimum_required(VERSION 3.8)
project(tennisball_follower)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(std_msgs REQUIRED)

set(msg_files
  "msg/BoundingBox2D.msg"
  "msg/BoundingBoxes2D.msg"
)

rosidl_generate_interfaces(${PROJECT_NAME}
  ${msg_files}
  DEPENDENCIES std_msgs
)

install(PROGRAMS
  scripts/setup_cuda_env.sh
  scripts/webcam_publisher.py
  scripts/yolov8_detector.py
  scripts/tennis_ball_follower.py
  DESTINATION lib/${PROJECT_NAME}
)

install(FILES
  scripts/yolo_onnx_inference.py
  scripts/preview_overlay.py
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY
  scripts/control
  DESTINATION lib/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.py"
)

install(DIRECTORY
  launch
  config
  DESTINATION share/${PROJECT_NAME}
)

ament_export_dependencies(rosidl_default_runtime)

ament_package()
