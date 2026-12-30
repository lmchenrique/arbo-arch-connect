# Geometry-only importer for the triangulated OBJ files from the Arbo Arch catalogue.
require 'sketchup.rb'

module ArboArchConnect
  def self.mesh(path)
    raise ArgumentError, 'OBJ exceeds 64 MiB' if File.size(path) > 64 * 1024 * 1024
    mesh = Geom::PolygonMesh.new
    points = [nil]
    File.foreach(path) do |line|
      tag, *parts = line.split
      case tag
      when 'v'
        x, y, z = parts.first(3).map { |s| Float(s) }
        raise ArgumentError, 'Invalid OBJ vertex' unless [x, y, z].all? { |n| n && n.finite? }
        points << mesh.add_point(Geom::Point3d.new(x.m, (-z).m, y.m))
      when 'f'
        raise ArgumentError, 'Triangulated OBJ required' unless parts.length == 3
        face = parts.map do |s|
          index = Integer(s.split('/').first, 10)
          raise ArgumentError, 'Invalid OBJ index' unless index.positive?
          points.fetch(index)
        end
        mesh.add_polygon(*face) if face.uniq.length == 3
      end
    end
    raise ArgumentError, 'No triangles' if mesh.count_polygons.zero?
    mesh
  end

  def self.import
    path = UI.openpanel('Arbo Arch | OBJ', nil, '*.obj')
    return unless path
    geometry = mesh(path)
    model = Sketchup.active_model
    model.start_operation('Arbo Arch', true)
    started = true
    group = model.active_entities.add_group
    group.name = "Arbo Arch | #{File.basename(path, '.*')}"
    group.set_attribute('ArboArch', 'model_id', File.basename(path, '.*'))
    raise 'No valid faces' if group.entities.add_faces_from_mesh(geometry, 0).zero?
    model.commit_operation
  rescue StandardError => e
    model.abort_operation if started
    UI.messagebox("Arbo Arch | #{e.message}")
  end
  unless file_loaded?(__FILE__)
    UI.menu('Extensions').add_item('Arbo Arch | OBJ') { import }
    file_loaded(__FILE__)
  end
end
