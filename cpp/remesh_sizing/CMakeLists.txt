cmake_minimum_required(VERSION 3.16)
project(remesh_sizing CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

find_package(CGAL 6.0 REQUIRED)

add_executable(remesh_sizing main.cpp)
target_link_libraries(remesh_sizing PRIVATE CGAL::CGAL)
