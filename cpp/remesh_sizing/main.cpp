// remesh_sizing: remallado isotrópico de CGAL con un campo de tamaño por vértice.
//
// Uso: remesh_sizing <entrada.ply|obj|off> <salida.ply|obj|off> <tamanos.txt> <n_iter>
//
// tamanos.txt: una longitud de arista objetivo por línea, en el orden de los
// vértices de la malla de entrada. El tamaño en un punto cualquiera se obtiene
// proyectándolo sobre la malla de ENTRADA (AABB tree) e interpolando
// baricéntricamente los tamaños de los tres vértices de la cara encontrada.
//
// Basado en isotropic_remeshing_with_custom_sizing_example.cpp (CGAL >= 6.0).
//
// Códigos de salida: 0 ok, 2 argumentos, 3 lectura, 4 conteo de tamaños,
// 5 tamaños no válidos, 6 excepción al remallar, 7 escritura.

#include <CGAL/Exact_predicates_inexact_constructions_kernel.h>
#include <CGAL/Surface_mesh.h>
#include <CGAL/AABB_tree.h>
#include <CGAL/AABB_traits_3.h>
#include <CGAL/AABB_face_graph_triangle_primitive.h>
#include <CGAL/Polygon_mesh_processing/IO/polygon_mesh_io.h>
#include <CGAL/Polygon_mesh_processing/locate.h>
#include <CGAL/Polygon_mesh_processing/remesh.h>
#include <CGAL/Polygon_mesh_processing/triangulate_faces.h>
#include <CGAL/version.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <fstream>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include <vector>

typedef CGAL::Exact_predicates_inexact_constructions_kernel K;
typedef CGAL::Surface_mesh<K::Point_3> Mesh;
namespace PMP = CGAL::Polygon_mesh_processing;

typedef CGAL::AABB_face_graph_triangle_primitive<Mesh> Primitive;
typedef CGAL::AABB_traits_3<K, Primitive> AABB_traits;
typedef CGAL::AABB_tree<AABB_traits> Tree;

class Interpolated_sizing_field
{
public:
  typedef K::FT FT;
  typedef K::Point_3 Point_3;
  typedef boost::graph_traits<Mesh>::vertex_descriptor vertex_descriptor;
  typedef boost::graph_traits<Mesh>::halfedge_descriptor halfedge_descriptor;

  Interpolated_sizing_field(const Mesh& ref, const std::vector<double>& sizes)
    : m_ref(ref), m_sizes(sizes), m_tree_ptr(std::make_shared<Tree>())
  {
    PMP::build_AABB_tree(m_ref, *m_tree_ptr);
  }

  FT size_at(const Point_3& p) const
  {
    const auto loc = PMP::locate_with_AABB_tree(p, *m_tree_ptr, m_ref);
    halfedge_descriptor h = halfedge(loc.first, m_ref);
    // locate(): las coordenadas baricéntricas siguen el orden
    // source(h), target(h), target(next(h)).
    const double s0 = m_sizes[source(h, m_ref).idx()];
    const double s1 = m_sizes[target(h, m_ref).idx()];
    const double s2 = m_sizes[target(next(h, m_ref), m_ref).idx()];
    return loc.second[0] * s0 + loc.second[1] * s1 + loc.second[2] * s2;
  }

  FT at(const vertex_descriptor v, const Mesh& pmesh) const
  {
    return size_at(pmesh.point(v));
  }

  std::optional<FT> is_too_long(const vertex_descriptor va, const vertex_descriptor vb,
                                const Mesh& pmesh) const
  {
    const FT sqlen = CGAL::squared_distance(pmesh.point(va), pmesh.point(vb));
    const FT s = (std::min)(at(va, pmesh), at(vb, pmesh));
    const FT sqtarg = CGAL::square(4. / 3. * s);
    if (sqlen > sqtarg) return sqlen;
    return std::nullopt;
  }

  std::optional<FT> is_too_short(const halfedge_descriptor h, const Mesh& pmesh) const
  {
    const vertex_descriptor va = source(h, pmesh), vb = target(h, pmesh);
    const FT sqlen = CGAL::squared_distance(pmesh.point(va), pmesh.point(vb));
    const FT s = (std::min)(at(va, pmesh), at(vb, pmesh));
    const FT sqtarg = CGAL::square(4. / 5. * s);
    if (sqlen < sqtarg) return sqlen;
    return std::nullopt;
  }

  Point_3 split_placement(const halfedge_descriptor h, const Mesh& pmesh) const
  {
    return CGAL::midpoint(pmesh.point(source(h, pmesh)), pmesh.point(target(h, pmesh)));
  }

  // El tamaño se evalúa siempre por posición, así que no hay nada que registrar.
  void register_split_vertex(const vertex_descriptor, const Mesh&) {}

private:
  const Mesh& m_ref;
  const std::vector<double>& m_sizes;
  // compartido: CGAL copia el campo de tamaño al pasarlo a la relajación tangencial
  std::shared_ptr<Tree> m_tree_ptr;
};

int main(int argc, char* argv[])
{
  if (argc == 2 && std::string(argv[1]) == "--version") {
    std::cout << "remesh_sizing 1.0 CGAL " << CGAL_VERSION_STR << std::endl;
    return 0;
  }
  if (argc != 5) {
    std::cerr << "Uso: remesh_sizing <entrada> <salida> <tamanos.txt> <n_iter>" << std::endl;
    return 2;
  }
  const std::string in_path = argv[1], out_path = argv[2], sizes_path = argv[3];
  const int n_iter = std::atoi(argv[4]);
  if (n_iter < 1) {
    std::cerr << "n_iter debe ser >= 1" << std::endl;
    return 2;
  }

  Mesh ref;
  if (!PMP::IO::read_polygon_mesh(in_path, ref) || is_empty(ref)) {
    std::cerr << "No se pudo leer la malla de entrada: " << in_path << std::endl;
    return 3;
  }
  if (!CGAL::is_triangle_mesh(ref)) {
    std::cerr << "La malla de entrada debe ser triangular" << std::endl;
    return 3;
  }

  std::vector<double> sizes;
  {
    std::ifstream f(sizes_path);
    double x;
    while (f >> x) sizes.push_back(x);
  }
  if (sizes.size() != num_vertices(ref)) {
    std::cerr << "Conteo de tamanos (" << sizes.size() << ") != vertices leidos ("
              << num_vertices(ref) << ")" << std::endl;
    return 4;
  }
  for (double s : sizes) {
    if (!std::isfinite(s) || s <= 0.) {
      std::cerr << "Tamano no valido (no finito o <= 0)" << std::endl;
      return 5;
    }
  }

  Mesh mesh = ref;
  Interpolated_sizing_field field(ref, sizes);

  const auto t0 = std::chrono::steady_clock::now();
  try {
    PMP::isotropic_remeshing(faces(mesh), field, mesh,
                             CGAL::parameters::number_of_iterations(n_iter)
                               .number_of_relaxation_steps(3));
  } catch (const std::exception& e) {
    std::cerr << "Excepcion al remallar: " << e.what() << std::endl;
    return 6;
  }
  const double secs =
    std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();

  mesh.collect_garbage();
  if (!CGAL::IO::write_polygon_mesh(out_path, mesh, CGAL::parameters::stream_precision(17))) {
    std::cerr << "No se pudo escribir: " << out_path << std::endl;
    return 7;
  }
  std::cout << "vertices " << num_vertices(mesh) << " caras " << num_faces(mesh)
            << " segundos_remallado " << secs << std::endl;
  return 0;
}
