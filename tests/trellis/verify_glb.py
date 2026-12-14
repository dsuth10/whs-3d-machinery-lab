"""Validate the GLBs produced by the native TRELLIS.2 comparison."""
import hashlib
import json
import math
import struct
import sys
from pathlib import Path


def verify(path):
    data = path.read_bytes()
    magic, version, size = struct.unpack_from("<4sII", data)
    assert (magic, version, size) == (b"glTF", 2, len(data)), "GLB header"
    json_size, json_type = struct.unpack_from("<II", data, 12)
    assert json_type == 0x4E4F534A and json_size % 4 == 0, "JSON chunk"
    json_end = 20 + json_size
    doc = json.loads(data[20:json_end])
    binary_size, binary_type = struct.unpack_from("<II", data, json_end)
    assert binary_type == 0x004E4942 and binary_size % 4 == 0, "BIN chunk"
    binary = memoryview(data)[json_end + 8:]
    assert len(binary) == binary_size, "BIN chunk length"
    assert len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0]
    buffer_size = doc["buffers"][0]["byteLength"]
    assert 0 <= binary_size - buffer_size < 4, "Buffer length"

    def view(index):
        item = doc["bufferViews"][index]
        offset = item.get("byteOffset", 0)
        end = offset + item["byteLength"]
        assert item["buffer"] == 0 and 0 <= offset < end <= buffer_size
        return item, binary[offset:end]

    def accessor(index, expected_type, components):
        item = doc["accessors"][index]
        layout = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}
        assert item["type"] == expected_type and "sparse" not in item
        reader = struct.Struct("<" + components * layout[item["componentType"]])
        count = item["count"]
        limits, buffer = view(item["bufferView"])
        stride = limits.get("byteStride", reader.size)
        offset = item.get("byteOffset", 0)
        assert stride >= reader.size and count > 0 and offset >= 0
        assert offset + (count - 1) * stride + reader.size <= len(buffer)
        return item, (reader.unpack_from(buffer, offset + i * stride) for i in range(count))

    vertices = triangles = 0
    bounds_min = [math.inf] * 3
    bounds_max = [-math.inf] * 3
    primitive_count = uv_primitive_count = textured_primitives = 0
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            primitive_count += 1
            assert primitive.get("mode", 4) == 4, "Expected triangles"
            position, values = accessor(primitive["attributes"]["POSITION"], "VEC3", 3)
            assert position["componentType"] == 5126
            low = [math.inf] * 3
            high = [-math.inf] * 3
            for point in values:
                for axis, value in enumerate(point):
                    assert math.isfinite(value), "Non-finite vertex coordinate"
                    low[axis] = min(low[axis], value)
                    high[axis] = max(high[axis], value)
            assert all(math.isclose(a, b, abs_tol=1e-6) for a, b in zip(low, position["min"]))
            assert all(math.isclose(a, b, abs_tol=1e-6) for a, b in zip(high, position["max"]))
            bounds_min = list(map(min, bounds_min, low))
            bounds_max = list(map(max, bounds_max, high))
            index, values = accessor(primitive["indices"], "SCALAR", 1)
            assert index["componentType"] in (5121, 5123, 5125) and index["count"] % 3 == 0
            assert all(value < position["count"] for value, in values), "Index outside vertices"
            if "TEXCOORD_0" in primitive["attributes"]:
                uv_primitive_count += 1
                uv, coordinates = accessor(primitive["attributes"]["TEXCOORD_0"], "VEC2", 2)
                assert uv["count"] == position["count"]
                assert all(math.isfinite(x) and math.isfinite(y) for x, y in coordinates)
            if "material" in primitive:
                material = doc["materials"][primitive["material"]]["pbrMetallicRoughness"]
                if "baseColorTexture" in material:
                    assert "TEXCOORD_0" in primitive["attributes"]
                    for key in ("baseColorTexture", "metallicRoughnessTexture"):
                        texture = doc["textures"][material[key]["index"]]
                        doc["images"][texture["source"]]
                    textured_primitives += 1
            vertices += position["count"]
            triangles += index["count"] // 3
    assert triangles > 0, "Empty mesh"
    assert all(a < b for a, b in zip(bounds_min, bounds_max)), "Flat or empty mesh bounds"

    images = []
    for item in doc.get("images", []):
        assert item["mimeType"] == "image/png"
        _, image = view(item["bufferView"])
        assert image[:8].tobytes() == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack_from(">II", image, 16)
        assert width and height
        images.append({"width": width, "height": height, "bytes": len(image)})

    return {
        "status": "passed",
        "file": path.name,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "vertices_in_export": vertices,
        "triangles": triangles,
        "mesh_count": len(doc["meshes"]),
        "primitive_count": primitive_count,
        "nodes": [node.get("name") for node in doc["nodes"]],
        "bounds_min": bounds_min,
        "bounds_max": bounds_max,
        "unscaled_extents": [b - a for a, b in zip(bounds_min, bounds_max)],
        "uv_primitive_count": uv_primitive_count,
        "pbr_textured_primitive_count": textured_primitives,
        "embedded_pngs": images,
    }


if __name__ == "__main__":
    for argument in sys.argv[1:]:
        glb = Path(argument)
        evidence = verify(glb)
        rendered = json.dumps(evidence, indent=2)
        glb.with_name("glb-validation.json").write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
