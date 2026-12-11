"""ComfyUI bu klasörü `ComfyUI/custom_nodes/` altında bulunca bu dosyayı yükler
ve NODE_CLASS_MAPPINGS içindeki node'ları kaydeder."""

from .nodes.example_nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
