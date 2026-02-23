"""DearPyGui Node Editor UI for Lowkey"""
import dearpygui.dearpygui as dpg
from typing import Dict, List, Optional, Tuple, Type
import json
import os
import sys

try:
    import tkinter as tk
    from tkinter import filedialog
    HAS_TKINTER = True
except ImportError:
    HAS_TKINTER = False

from src.audio.engine import AudioEngine
from src.audio.nodes import (
    AudioNode, NodeParameter, ParameterType,
    InputNode, OutputNode, GainNode, 
    DistortionNode, LowPassNode, PitchShiftNode,
    CompressorNode, ParametricEQNode, AddNode,
    MultiplyNode, DelayNode, SaturationNode,
    BitDepthReductionNode, SampleRateReductionNode,
    SpectralTiltNode, LimiterNode
)
from src.audio.control import (
    ControlNode, ConstantNode, LFONode, SmootherNode,
    MapperNode, EnvelopeFollowerNode, ControlMathNode
)
from src.graph.graph import AudioGraph, Connection


# Node type registry
NODE_REGISTRY: Dict[str, Type] = {
    "input": InputNode,
    "output": OutputNode,
    "gain": GainNode,
    "distortion": DistortionNode,
    "lowpass": LowPassNode,
    "pitch_shift": PitchShiftNode,
    "compressor": CompressorNode,
    "parametric_eq": ParametricEQNode,
    "add": AddNode,
    "multiply": MultiplyNode,
    "delay": DelayNode,
    "saturation": SaturationNode,
    "bit_depth_reduction": BitDepthReductionNode,
    "sample_rate_reduction": SampleRateReductionNode,
    "spectral_tilt": SpectralTiltNode,
    "limiter": LimiterNode,
    # Control nodes (Phase 2)
    "constant": ConstantNode,
    "lfo": LFONode,
    "smoother": SmootherNode,
    "mapper": MapperNode,
    "envelope_follower": EnvelopeFollowerNode,
    "control_math": ControlMathNode,
}

# Colors for different node types
NODE_COLORS = {
    "input": (100, 200, 100),      # Green
    "output": (200, 100, 100),     # Red
    "gain": (100, 150, 200),       # Blue
    "distortion": (200, 150, 100), # Orange
    "lowpass": (150, 100, 200),    # Purple
    "pitch_shift": (200, 200, 100), # Yellow
    "compressor": (180, 150, 200),  # Light purple
    "parametric_eq": (150, 180, 200), # Light blue
    "add": (200, 180, 100),         # Light orange
    "multiply": (180, 200, 150),    # Light green
    "delay": (200, 200, 150),       # Light yellow
    "saturation": (200, 150, 150),  # Light red
    "bit_depth_reduction": (150, 150, 200),  # Light blue-gray
    "sample_rate_reduction": (200, 150, 200),  # Light magenta
    "spectral_tilt": (150, 200, 150),  # Light green
    "limiter": (200, 180, 120),  # Light orange-brown
    # Control nodes - cyan/teal theme
    "constant": (100, 200, 200),    # Cyan
    "lfo": (150, 220, 200),         # Light cyan
    "smoother": (120, 200, 220),    # Light blue-cyan
    "mapper": (100, 180, 200),      # Blue-cyan
    "envelope_follower": (140, 210, 210), # Cyan-blue
    "control_math": (110, 190, 210), # Slate cyan
}


class LowkeyApp:
    """Main application class for Lowkey audio processor"""
    
    def __init__(self):
        self.graph = AudioGraph()
        self.engine = AudioEngine(self.graph)
        
        # UI state
        self._selected_node_id: Optional[str] = None
        self._node_ui_map: Dict[str, int] = {}  # audio node id -> dpg node id
        self._link_ui_map: Dict[Tuple[str, str, Optional[str]], int] = {}  # (src, dst, param) -> dpg link id
        self._attribute_map: Dict[int, Tuple[str, bool, Optional[str]]] = {}  # dpg attr id -> (node_id, is_output, param_name)
        
        # Visualization
        self._waveform_plots: Dict[str, int] = {}  # node_id -> plot_id
        self._visualization_enabled = False
        
        # Device selector widget IDs
        self._input_device_combo_id = None
        self._output_device_combo_id = None
        
        # Window IDs
        self._main_window = None
        self._node_editor = None
        self._inspector_window = None
        self._control_panel = None
        self._palette_window = None
        
        # Zoom state
        self._zoom_level = 1.0
        self._zoom_min = 0.3
        self._zoom_max = 3.0
        self._zoom_speed = 0.1
        self._zoom_fonts: Dict[float, int] = {}
        self._base_font_size = 13
        
    def setup(self):
        """Initialize DearPyGui context and create UI"""
        dpg.create_context()
        
        self._setup_zoom_fonts()
        self._setup_theme()
        
        # Create windows
        self._create_node_palette()
        self._create_node_editor()
        self._create_inspector()
        self._create_menu_bar()
        self._create_control_panel()
        
        # Setup viewport
        dpg.create_viewport(
            title="Lowkey - Node-Based Voice Processor",
            width=1400,
            height=900,
            min_width=900,
            min_height=600
        )
        dpg.setup_dearpygui()
        
        # Set callbacks
        self.engine.set_level_callback(self._update_levels)
        dpg.set_viewport_resize_callback(self._on_viewport_resize)
    
    def _on_viewport_resize(self, sender, app_data):
        """Handle viewport resize - update panel positions and sizes"""
        self._update_layout()
    
    def _update_layout(self):
        """Update panel positions and sizes based on viewport size"""
        vp_width = dpg.get_viewport_client_width()
        vp_height = dpg.get_viewport_client_height()
        
        if vp_width <= 0 or vp_height <= 0:
            return
        
        menu_height = 22
        control_height = 100
        palette_width = 180
        inspector_width = 270
        padding = 5
        
        # Control panel
        dpg.configure_item(self._control_panel,
                          pos=(padding, menu_height),
                          width=vp_width - padding * 2,
                          height=control_height)
        
        # Content area
        content_top = menu_height + control_height + padding
        content_height = vp_height - content_top - padding
        
        # Palette
        dpg.configure_item(self._palette_window,
                          pos=(padding, content_top),
                          width=palette_width,
                          height=content_height)
        
        # Inspector
        inspector_x = vp_width - inspector_width - padding
        dpg.configure_item(self._inspector_window,
                          pos=(inspector_x, content_top),
                          width=inspector_width,
                          height=content_height)
        
        # Graph (center)
        graph_x = padding + palette_width + padding
        graph_width = vp_width - palette_width - inspector_width - padding * 4
        dpg.configure_item(self._main_window,
                          pos=(graph_x, content_top),
                          width=graph_width,
                          height=content_height)
    
    @staticmethod
    def _find_system_font():
        """Locate a usable TTF font on the system"""
        if sys.platform == 'win32':
            windir = os.environ.get('WINDIR', r'C:\Windows')
            candidates = [
                os.path.join(windir, 'Fonts', 'segoeui.ttf'),
                os.path.join(windir, 'Fonts', 'arial.ttf'),
                os.path.join(windir, 'Fonts', 'tahoma.ttf'),
            ]
        elif sys.platform == 'darwin':
            candidates = [
                '/System/Library/Fonts/Helvetica.ttc',
                '/System/Library/Fonts/SFNSText.ttf',
            ]
        else:
            candidates = [
                '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
            ]
        for path in candidates:
            if os.path.exists(path):
                return path
        return None

    def _setup_zoom_fonts(self):
        """Pre-create fonts at discrete zoom levels for node editor scaling"""
        font_path = self._find_system_font()
        if not font_path:
            return
        zoom_steps = [
            0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9,
            1.0, 1.1, 1.2, 1.3, 1.5, 1.7, 2.0, 2.5, 3.0
        ]
        with dpg.font_registry():
            for zoom in zoom_steps:
                size = max(8, round(self._base_font_size * zoom))
                self._zoom_fonts[zoom] = dpg.add_font(font_path, size)

    def _setup_theme(self):
        """Setup the application theme"""
        with dpg.theme() as global_theme:
            with dpg.theme_component(dpg.mvAll):
                dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (30, 30, 35, 255))
                dpg.add_theme_color(dpg.mvThemeCol_TitleBg, (40, 40, 50, 255))
                dpg.add_theme_color(dpg.mvThemeCol_TitleBgActive, (50, 50, 65, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Button, (60, 60, 75, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (80, 80, 100, 255))
                dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (45, 45, 55, 255))
                dpg.add_theme_color(dpg.mvThemeCol_SliderGrab, (100, 150, 200, 255))
                dpg.add_theme_style(dpg.mvStyleVar_WindowRounding, 5)
                dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 3)
        dpg.bind_theme(global_theme)
        
        # Node editor specific theme
        with dpg.theme() as self._node_theme:
            with dpg.theme_component(dpg.mvNodeEditor):
                dpg.add_theme_color(dpg.mvNodeCol_NodeBackground, (50, 50, 60, 200), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_NodeBackgroundHovered, (60, 60, 75, 200), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_NodeBackgroundSelected, (70, 70, 90, 200), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_TitleBar, (70, 130, 180, 255), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_TitleBarHovered, (80, 145, 200, 255), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_TitleBarSelected, (90, 160, 220, 255), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_Link, (100, 180, 255, 255), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_LinkHovered, (140, 200, 255, 255), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_LinkSelected, (180, 220, 255, 255), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_Pin, (150, 200, 250, 255), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_color(dpg.mvNodeCol_PinHovered, (200, 225, 255, 255), category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_style(dpg.mvNodeStyleVar_NodeCornerRounding, 5, category=dpg.mvThemeCat_Nodes)
                dpg.add_theme_style(dpg.mvNodeStyleVar_NodePadding, 8, 8, category=dpg.mvThemeCat_Nodes)
    
    def _create_menu_bar(self):
        """Create the main menu bar"""
        with dpg.viewport_menu_bar():
            with dpg.menu(label="File"):
                dpg.add_menu_item(label="New", callback=self._on_new)
                dpg.add_menu_item(label="Open...", callback=self._on_open)
                dpg.add_menu_item(label="Save...", callback=self._on_save)
                dpg.add_separator()
                dpg.add_menu_item(label="Exit", callback=self._on_exit)
            
            with dpg.menu(label="Macros"):
                dpg.add_menu_item(label="Assign Current Graph to Macro...", callback=self._on_assign_macro)
                dpg.add_menu_item(label="Load Macro...", callback=self._on_load_macro)
                dpg.add_separator()
                # Quick macro slots
                for i in range(1, 6):
                    dpg.add_menu_item(label=f"Save Macro {i}", callback=self._on_save_macro_slot, user_data=i)
                    dpg.add_menu_item(label=f"Load Macro {i}", callback=self._on_load_macro_slot, user_data=i)
                    if i < 5:
                        dpg.add_separator()
            
        
            with dpg.menu(label="Help"):
                dpg.add_menu_item(label="About", callback=self._on_about)
    
    def _populate_output_menu(self):
        """Legacy method - output menu moved to inspector"""
        pass
    
    def _create_control_panel(self):
        """Create the control panel with play/stop and meters"""
        self._control_panel = dpg.add_window(
            label="Control Panel",
            width=1380,
            height=35,
            pos=(5, 22),
            no_resize=True,
            no_move=True,
            no_collapse=True,
            no_close=True,
            no_title_bar=True,
            no_scrollbar=True
        )
        
        with dpg.group(horizontal=True, parent=self._control_panel):
            dpg.add_button(label="Start", callback=self._on_audio_start, width=60)
            dpg.add_button(label="Stop", callback=self._on_audio_stop, width=60)
            dpg.add_spacer(width=15)
            dpg.add_button(label="Bypass", callback=self._on_bypass_toggle, width=60)
            dpg.add_spacer(width=15)
            self._status_text = dpg.add_text("Status: Stopped", color=(200, 200, 200))
            dpg.add_spacer(width=15)
            dpg.add_text("In:")
            self._input_meter = dpg.add_progress_bar(default_value=0, width=100)
            dpg.add_spacer(width=8)
            dpg.add_text("Out:")
            self._output_meter = dpg.add_progress_bar(default_value=0, width=100)
            dpg.add_spacer(width=15)
            latency = self.engine.get_latency()
            self._latency_text = dpg.add_text(f"Latency: {latency:.1f}ms")
    
    def _create_node_palette(self):
        """Create the left panel with draggable node types"""
        self._palette_window = dpg.add_window(
            label="Nodes",
            width=180,
            height=760,
            pos=(5, 62),
            no_resize=True,
            no_move=True,
            no_collapse=True,
            no_close=True
        )
        
        with dpg.group(parent=self._palette_window):
            dpg.add_text("Click to add", color=(150, 150, 150))
            dpg.add_separator()
            dpg.add_spacer(height=5)
            
            for node_type, node_class in NODE_REGISTRY.items():
                dpg.add_button(
                    label=f"+ {node_class.display_name}",
                    callback=self._on_add_node,
                    user_data=node_type,
                    width=-1
                )
                dpg.add_spacer(height=3)
    
    def _create_node_editor(self):
        """Create the main node editor canvas"""
        self._main_window = dpg.add_window(
            label="Graph",
            width=920,
            height=760,
            pos=(190, 62),
            no_resize=True,
            no_move=True,
            no_collapse=True,
            no_close=True
        )
        
        dpg.add_text("Delete: remove selection | Scroll: zoom | Middle-drag: pan", color=(120, 120, 120), parent=self._main_window)
        
        self._node_editor = dpg.add_node_editor(
            callback=self._on_link_created,
            delink_callback=self._on_link_deleted,
            minimap=True,
            minimap_location=dpg.mvNodeMiniMap_Location_BottomRight,
            parent=self._main_window
        )
        dpg.bind_item_theme(self._node_editor, self._node_theme)
        
        # Register keyboard and mouse handlers
        with dpg.handler_registry():
            dpg.add_key_press_handler(dpg.mvKey_Delete, callback=self._on_delete_key_pressed)
            dpg.add_mouse_wheel_handler(callback=self._on_mouse_wheel)
    
    def _create_inspector(self):
        """Create the right panel for node parameter editing"""
        self._inspector_window = dpg.add_window(
            label="Inspector",
            width=270,
            height=760,
            pos=(1120, 62),
            no_resize=True,
            no_move=True,
            no_collapse=True,
            no_close=True
        )
        
        self._inspector_content = dpg.add_group(parent=self._inspector_window)
        self._update_inspector()
    
    def _on_add_node(self, sender, app_data, user_data):
        """Handle adding a new node from the palette"""
        node_type = user_data
        node_class = NODE_REGISTRY.get(node_type)
        
        if not node_class:
            return
        
        try:
            node = node_class()
            node.position = (300, 200)  # Default position
            self.graph.add_node(node)
            self._create_ui_node(node)
            
        except ValueError as e:
            # Singleton already exists
            print(f"Cannot add node: {e}")
    
    def _create_ui_node(self, node):
        """Create a DearPyGui node for an audio or control node"""
        color = NODE_COLORS.get(node.node_type, (150, 150, 150))
        
        with dpg.node(
            label=node.display_name,
            pos=node.position,
            parent=self._node_editor
        ) as dpg_node:
            
            # Apply color theme to this node
            with dpg.theme() as node_theme:
                with dpg.theme_component(dpg.mvNode):
                    dpg.add_theme_color(dpg.mvNodeCol_TitleBar, (*color, 255), category=dpg.mvThemeCat_Nodes)
                    dpg.add_theme_color(dpg.mvNodeCol_TitleBarHovered, tuple(min(c + 20, 255) for c in color) + (255,), category=dpg.mvThemeCat_Nodes)
                    dpg.add_theme_color(dpg.mvNodeCol_TitleBarSelected, tuple(min(c + 40, 255) for c in color) + (255,), category=dpg.mvThemeCat_Nodes)
            dpg.bind_item_theme(dpg_node, node_theme)
            
            # Input attributes (if node has inputs)
            if node.num_inputs > 0:
                for i in range(node.num_inputs):
                    with dpg.node_attribute(attribute_type=dpg.mvNode_Attr_Input) as attr:
                        # Different labels for audio vs control inputs
                        if hasattr(node, '__class__') and 'Control' in str(node.__class__.__bases__):
                            dpg.add_text(f"Control In {i}" if node.num_inputs > 1 else "Control In")
                        else:
                            dpg.add_text(f"Audio In {i}" if node.num_inputs > 1 else "Audio In")
                        self._attribute_map[attr] = (node.id, False, None)
            
            # Output attribute (if node has outputs)
            if node.num_outputs > 0:
                with dpg.node_attribute(attribute_type=dpg.mvNode_Attr_Output) as attr:
                    # Different labels for audio vs control outputs
                    if hasattr(node, '__class__') and 'Control' in str(node.__class__.__bases__):
                        dpg.add_text("Control Out")
                    else:
                        dpg.add_text("Audio Out")
                    self._attribute_map[attr] = (node.id, True, None)
            
            # Parameter input attributes (for AudioNodes that can be modulated)
            param_defs = []
            try:
                getter = getattr(node, 'get_parameter_definitions', None)
                if callable(getter):
                    param_defs = getter()
            except Exception:
                param_defs = []

            for param_def in param_defs:
                # Only add modulation inputs for numeric parameters
                if param_def.param_type in [ParameterType.FLOAT, ParameterType.INT]:
                    with dpg.node_attribute(attribute_type=dpg.mvNode_Attr_Input) as attr:
                        dpg.add_text(f"{param_def.name}")
                        # Use negative input index to indicate parameter modulation
                        self._attribute_map[attr] = (node.id, False, param_def.name)
            
            # Waveform visualization for audio nodes
            is_control = False
            try:
                if 'Control' in str(node.__class__.__bases__):
                    is_control = True
            except Exception:
                is_control = False

            if not is_control:
                with dpg.node_attribute(attribute_type=dpg.mvNode_Attr_Static):
                    # Create a small plot for waveform visualization
                    with dpg.plot(width=120, height=40, no_title=True, no_menus=True, no_box_select=True) as plot_id:
                        dpg.add_plot_axis(dpg.mvXAxis, no_tick_marks=True, no_tick_labels=True)
                        with dpg.plot_axis(dpg.mvYAxis, no_tick_marks=True, no_tick_labels=True):
                                # Initialize with zeros
                                waveform_data = [0.0] * 64
                                x = list(range(len(waveform_data)))
                                dpg.add_line_series(x, waveform_data, parent=dpg.last_item())
                    
                    # Store plot ID for updates
                    if not hasattr(self, '_waveform_plots'):
                        self._waveform_plots = {}
                    self._waveform_plots[node.id] = plot_id
        
        self._node_ui_map[node.id] = dpg_node
        
        # Set up click handler for selection
        with dpg.item_handler_registry() as handler:
            dpg.add_item_clicked_handler(callback=self._on_node_clicked, user_data=node.id)
        dpg.bind_item_handler_registry(dpg_node, handler)
    
    def _on_node_clicked(self, sender, app_data, user_data):
        """Handle node selection"""
        self._selected_node_id = user_data
        # Try to focus the clicked node (visual feedback)
        try:
            dpg.focus_item(sender)
        except Exception:
            pass
        self._update_inspector()
    
    def _on_link_created(self, sender, app_data):
        """Handle creating a connection between nodes"""
        attr1, attr2 = app_data
        
        if attr1 not in self._attribute_map or attr2 not in self._attribute_map:
            print(f"Unknown attributes: {attr1}, {attr2}")
            return
        
        node1_id, node1_is_output, node1_param = self._attribute_map[attr1]
        node2_id, node2_is_output, node2_param = self._attribute_map[attr2]
        
        # Determine connection type
        if node1_is_output and not node2_is_output:
            # attr1 is output, attr2 is input
            src_node_id, dst_node_id = node1_id, node2_id
            src_attr, dst_attr = attr1, attr2
            target_param = node2_param
        elif node2_is_output and not node1_is_output:
            # attr2 is output, attr1 is input
            src_node_id, dst_node_id = node2_id, node1_id
            src_attr, dst_attr = attr2, attr1
            target_param = node1_param
        else:
            # Invalid: both outputs or both inputs
            print("Invalid connection: must connect output to input")
            return
        
        # Create connection in graph
        if self.graph.connect(src_node_id, dst_node_id, target_parameter=target_param):
            # Create the visual link in DearPyGui
            link_id = dpg.add_node_link(src_attr, dst_attr, parent=self._node_editor)
            # Use tuple that includes parameter for parameter connections
            link_key = (src_node_id, dst_node_id, target_param)
            self._link_ui_map[link_key] = link_id
        else:
            print(f"Connection failed (cycle, already connected, or invalid parameter)")
    
    def _on_link_deleted(self, sender, app_data):
        """Handle deleting a connection"""
        link_id = app_data
        # Find which connection this link represents
        for link_key, stored_link_id in list(self._link_ui_map.items()):
            if stored_link_id == link_id:
                # Unpack stored key (src_id, dst_id, param)
                try:
                    src_id, dst_id, param = link_key
                except Exception:
                    # Fallback for older key shapes
                    src_id, dst_id = link_key[0], link_key[1]
                    param = None

                # Remove from graph (include parameter if present)
                if param is not None:
                    self.graph.disconnect(src_id, dst_id, target_parameter=param)
                else:
                    self.graph.disconnect(src_id, dst_id)

                del self._link_ui_map[link_key]
                break
    
    def _on_delete_key_pressed(self, sender, app_data):
        """Handle Delete key press - remove selected nodes and links"""
        # Delete selected links
        selected_links = dpg.get_selected_links(self._node_editor)
        for link_id in selected_links:
            for link_key, stored_link_id in list(self._link_ui_map.items()):
                if stored_link_id == link_id:
                    src_id, dst_id, param = link_key
                    self.graph.disconnect(src_id, dst_id, target_parameter=param)
                    del self._link_ui_map[link_key]
                    dpg.delete_item(link_id)
                    break
        
        # Delete selected nodes (include our internally-selected node)
        selected_nodes = list(dpg.get_selected_nodes(self._node_editor))
        if self._selected_node_id is not None:
            ui_id = self._node_ui_map.get(self._selected_node_id)
            if ui_id and ui_id not in selected_nodes:
                selected_nodes.append(ui_id)

        for dpg_node_id in selected_nodes:
            # Find audio node ID
            audio_node_id = None
            for node_id, ui_node_id in list(self._node_ui_map.items()):
                if ui_node_id == dpg_node_id:
                    audio_node_id = node_id
                    break
            
            if not audio_node_id:
                continue
                
            node = self.graph.get_node(audio_node_id)
            if node and node.singleton:
                continue  # Can't delete Input/Output nodes
            
            # Remove connections
            for link_key, link_id in list(self._link_ui_map.items()):
                src_id, dst_id, param = link_key
                
                if src_id == audio_node_id or dst_id == audio_node_id:
                    self.graph.disconnect(src_id, dst_id, target_parameter=param)
                    dpg.delete_item(link_id)
                    del self._link_ui_map[link_key]
            
            # Remove from attribute map
            for attr_id, attr_val in list(self._attribute_map.items()):
                # attr_val expected to be a tuple like (node_id, is_output, param)
                try:
                    node_id = attr_val[0]
                except Exception:
                    node_id = None

                if node_id == audio_node_id:
                    del self._attribute_map[attr_id]
            
            # Remove UI node and graph node
            dpg.delete_item(dpg_node_id)
            del self._node_ui_map[audio_node_id]
            self.graph.remove_node(audio_node_id)
            
            if self._selected_node_id == audio_node_id:
                self._selected_node_id = None
                self._update_inspector()
    
    def _on_mouse_wheel(self, sender, app_data):
        """Handle mouse wheel for zoom — scale node positions relative to cursor"""
        if not self._node_editor:
            return
        
        mouse_pos = dpg.get_mouse_pos()
        
        try:
            editor_pos = dpg.get_item_pos(self._main_window)
        except Exception:
            return
        
        try:
            editor_size = [dpg.get_item_width(self._main_window), dpg.get_item_height(self._main_window)]
        except Exception:
            return
        
        if not (editor_pos[0] <= mouse_pos[0] <= editor_pos[0] + editor_size[0] and
                editor_pos[1] <= mouse_pos[1] <= editor_pos[1] + editor_size[1]):
            return
        
        scroll_delta = app_data
        old_zoom = self._zoom_level
        
        if scroll_delta > 0:
            self._zoom_level = min(self._zoom_max, self._zoom_level + self._zoom_speed)
        elif scroll_delta < 0:
            self._zoom_level = max(self._zoom_min, self._zoom_level - self._zoom_speed)
        
        if old_zoom == self._zoom_level:
            return
        
        scale_factor = self._zoom_level / old_zoom
        
        pivot_x = mouse_pos[0] - editor_pos[0]
        pivot_y = mouse_pos[1] - editor_pos[1]
        
        for node_id, dpg_node_id in self._node_ui_map.items():
            try:
                pos = dpg.get_item_pos(dpg_node_id)
                new_x = pivot_x + (pos[0] - pivot_x) * scale_factor
                new_y = pivot_y + (pos[1] - pivot_y) * scale_factor
                dpg.set_item_pos(dpg_node_id, [new_x, new_y])
            except Exception:
                continue

        self._apply_zoom_visuals()

    def _apply_zoom_visuals(self):
        """Update font and widget sizes to match current zoom level"""
        if self._zoom_fonts:
            nearest = min(self._zoom_fonts.keys(), key=lambda z: abs(z - self._zoom_level))
            dpg.bind_item_font(self._node_editor, self._zoom_fonts[nearest])

        base_plot_w, base_plot_h = 120, 40
        for node_id, plot_id in self._waveform_plots.items():
            try:
                new_w = max(40, int(base_plot_w * self._zoom_level))
                new_h = max(15, int(base_plot_h * self._zoom_level))
                dpg.configure_item(plot_id, width=new_w, height=new_h)
            except Exception:
                continue

    def _update_inspector(self):
        """Update the inspector panel for the selected node"""
        # Clear existing content
        dpg.delete_item(self._inspector_content, children_only=True)
        
        if not self._selected_node_id:
            with dpg.group(parent=self._inspector_content):
                dpg.add_text("Select a node to edit", color=(150, 150, 150))
            return
        
        node = self.graph.get_node(self._selected_node_id)
        if not node:
            return
        
        with dpg.group(parent=self._inspector_content):
            # Node title
            dpg.add_text(node.display_name, color=(200, 220, 255))
            dpg.add_separator()
            dpg.add_spacer(height=10)
            
            # Special handling for Input node - show input device selector
            if node.node_type == "input":
                self._create_input_device_selector()
                dpg.add_spacer(height=10)
                dpg.add_separator()
                dpg.add_spacer(height=10)
            
            # Special handling for Output node - show output device selector
            if node.node_type == "output":
                self._create_output_device_selector()
                dpg.add_spacer(height=10)
                dpg.add_separator()
                dpg.add_spacer(height=10)
            
            # Parameters
            for param_def in node.get_parameter_definitions():
                self._create_parameter_control(node, param_def)
                dpg.add_spacer(height=5)
            
            dpg.add_spacer(height=20)
            dpg.add_separator()
            dpg.add_spacer(height=10)
            
            # Delete button (not for input/output nodes)
            if not node.singleton:
                dpg.add_button(
                    label="Delete Node",
                    callback=self._on_delete_selected_node,
                    width=250
                )
    
    def _create_input_device_selector(self):
        """Create input device selector in inspector"""
        dpg.add_text("Input Device")
        
        devices = self.engine.get_input_devices()
        current_device = self.engine.get_current_input_device()
        
        # Build device list for combo - consolidate redundant API names
        device_names = []
        current_name = "(Select device)"
        
        # Group devices by name, removing API prefix duplication
        seen_names = set()
        for device in devices:
            device_name = device['name'].strip()
            # Remove leading API names to consolidate duplicates
            if device_name.startswith(('MME: ', 'DirectSound: ', 'WASAPI: ', 'WDM-KS: ')):
                # Extract just the device name part
                device_name = device_name.split(': ', 1)[1] if ': ' in device_name else device_name
            
            # Avoid showing same device multiple times across different APIs
            if device_name not in seen_names or len(devices) <= 3:  # Show all if few devices
                name = device_name
                device_names.append(name)
                seen_names.add(device_name)
                if device['index'] == current_device:
                    current_name = name
        
        if not device_names:
            device_names = ["(No devices found)"]
        
        self._input_device_combo_id = dpg.add_combo(
            items=device_names,
            default_value=current_name,
            callback=self._on_inspector_input_device_changed,
            user_data=devices,
            width=250
        )
    
    def _create_output_device_selector(self):
        """Create output device selector in inspector"""
        dpg.add_text("Output Device")
        dpg.add_text("💡 Select virtual audio device for Discord/Skype mic input", 
                    color=(150, 200, 255), wrap=250)
        
        # Get compatible outputs based on current input
        current_input = self.engine.get_current_input_device()
        devices = self.engine.get_output_devices(for_input_device=current_input)
        current_device = self.engine.get_current_output_device()
        
        # Build device list for combo - consolidate redundant API names
        device_names = []
        current_name = "(Select device)"
        
        if not devices and current_input is None:
            device_names = ["(Select input device first)"]
        elif not devices:
            device_names = ["(No compatible devices)"]
        else:
            # Group devices by name, removing API prefix duplication
            seen_names = set()
            for device in devices:
                device_name = device['name'].strip()
                # Remove leading API names to consolidate duplicates
                if device_name.startswith(('MME: ', 'DirectSound: ', 'WASAPI: ', 'WDM-KS: ')):
                    # Extract just the device name part
                    device_name = device_name.split(': ', 1)[1] if ': ' in device_name else device_name
                
                # Avoid showing same device multiple times
                if device_name not in seen_names or len(devices) <= 3:
                    name = device_name
                    device_names.append(name)
                    seen_names.add(device_name)
                    if device['index'] == current_device:
                        current_name = name
        
        dpg.add_combo(
            items=device_names,
            default_value=current_name,
            callback=self._on_inspector_output_device_changed,
            user_data=devices,
            width=250
        )
        
        if current_input is None:
            dpg.add_text("(Select input first)", color=(200, 150, 100))
    
    def _on_inspector_input_device_changed(self, sender, app_data, user_data):
        """Handle input device selection from inspector"""
        devices = user_data
        selected_name = app_data
        
        for device in devices:
            # Match against the clean device name (same format as display)
            device_name = device['name'].strip()
            if device_name.startswith(('MME: ', 'DirectSound: ', 'WASAPI: ', 'WDM-KS: ')):
                device_name = device_name.split(': ', 1)[1] if ': ' in device_name else device_name
            
            if device_name == selected_name:
                self.engine.set_input_device(device['index'])
                # Update the output device selector to show compatible devices
                self._refresh_output_device_selector()
                # Update input combo to ensure selection persists
                if self._input_device_combo_id:
                    dpg.set_value(self._input_device_combo_id, selected_name)
                break
    
    def _on_inspector_output_device_changed(self, sender, app_data, user_data):
        """Handle output device selection from inspector"""
        devices = user_data
        selected_name = app_data
        
        for device in devices:
            # Match against the clean device name (same format as display)
            device_name = device['name'].strip()
            if device_name.startswith(('MME: ', 'DirectSound: ', 'WASAPI: ', 'WDM-KS: ')):
                device_name = device_name.split(': ', 1)[1] if ': ' in device_name else device_name
            
            if device_name == selected_name:
                self.engine.set_output_device(device['index'])
                # Update combo to ensure selection persists
                if self._output_device_combo_id:
                    dpg.set_value(self._output_device_combo_id, selected_name)
                break
    
    def _refresh_output_device_selector(self):
        """Refresh output device selector after input device change"""
        if not self._output_device_combo_id:
            return
        
        # Get compatible outputs based on current input
        current_input = self.engine.get_current_input_device()
        devices = self.engine.get_output_devices(for_input_device=current_input)
        
        # Build new device list
        device_names = []
        if not devices and current_input is None:
            device_names = ["(Select input device first)"]
        elif not devices:
            device_names = ["(No compatible devices)"]
        else:
            seen_names = set()
            for device in devices:
                device_name = device['name'].strip()
                if device_name.startswith(('MME: ', 'DirectSound: ', 'WASAPI: ', 'WDM-KS: ')):
                    device_name = device_name.split(': ', 1)[1] if ': ' in device_name else device_name
                
                if device_name not in seen_names or len(devices) <= 3:
                    device_names.append(device_name)
                    seen_names.add(device_name)
        
        # Update combo items and reset selection
        dpg.configure_item(self._output_device_combo_id, items=device_names)
        dpg.set_value(self._output_device_combo_id, device_names[0] if device_names else "(Select device)")
    
    def _create_parameter_control(self, node: AudioNode, param: NodeParameter):
        """Create a UI control for a node parameter"""
        current_value = node.get_parameter(param.name)
        
        dpg.add_text(param.name.replace("_", " ").title())
        
        if param.param_type == ParameterType.FLOAT:
            # Create slider with input field next to it
            with dpg.group(horizontal=True, width=250):
                dpg.add_slider_float(
                    default_value=current_value,
                    min_value=param.min_value or 0,
                    max_value=param.max_value or 1,
                    callback=lambda s, a, u: self._on_param_changed(u[0], u[1], a),
                    user_data=(node.id, param.name),
                    width=180
                )
                dpg.add_input_float(
                    default_value=current_value,
                    callback=lambda s, a, u: self._on_param_changed(u[0], u[1], a),
                    user_data=(node.id, param.name),
                    width=60,
                    step=0,
                    format=f"%.2f"
                )
        
        elif param.param_type == ParameterType.INT:
            with dpg.group(horizontal=True, width=250):
                dpg.add_slider_int(
                    default_value=current_value,
                    min_value=int(param.min_value or 0),
                    max_value=int(param.max_value or 100),
                    callback=lambda s, a, u: self._on_param_changed(u[0], u[1], a),
                    user_data=(node.id, param.name),
                    width=180
                )
                dpg.add_input_int(
                    default_value=current_value,
                    callback=lambda s, a, u: self._on_param_changed(u[0], u[1], a),
                    user_data=(node.id, param.name),
                    width=60,
                    step=0
                )
        
        elif param.param_type == ParameterType.BOOL:
            dpg.add_checkbox(
                default_value=current_value,
                callback=lambda s, a, u: self._on_param_changed(u[0], u[1], a),
                user_data=(node.id, param.name)
            )
        
        elif param.param_type == ParameterType.CHOICE:
            if param.choices:
                dpg.add_combo(
                    items=param.choices,
                    default_value=current_value,
                    callback=lambda s, a, u: self._on_param_changed(u[0], u[1], a),
                    user_data=(node.id, param.name),
                    width=250
                )
    
    def _on_param_changed(self, node_id: str, param_name: str, value):
        """Handle parameter value changes"""
        node = self.graph.get_node(node_id)
        if node:
            node.set_parameter(param_name, value)
    
    def _on_delete_selected_node(self, sender, app_data):
        """Delete the currently selected node"""
        if not self._selected_node_id:
            return
        
        node = self.graph.get_node(self._selected_node_id)
        if node and node.singleton:
            return  # Can't delete singleton nodes
        
        # Remove UI node
        if self._selected_node_id in self._node_ui_map:
            dpg.delete_item(self._node_ui_map[self._selected_node_id])
            del self._node_ui_map[self._selected_node_id]
        
        # Remove from graph
        self.graph.remove_node(self._selected_node_id)
        
        self._selected_node_id = None
        self._update_inspector()
    
    def _update_levels(self, input_level: float, output_level: float):
        """Update level meters (called from audio thread)"""
        try:
            # Convert to 0-1 range (assuming input is RMS 0-1)
            dpg.set_value(self._input_meter, min(input_level * 3, 1.0))
            dpg.set_value(self._output_meter, min(output_level * 3, 1.0))
        except Exception:
            pass
    
    def _on_audio_start(self, sender=None, app_data=None):
        """Start audio processing"""
        # Check if graph is valid
        is_valid, error = self.graph.is_valid()
        if not is_valid:
            dpg.set_value(self._status_text, f"Status: {error}")
            return
        
        # Check if devices are selected
        if self.engine.get_current_input_device() is None:
            dpg.set_value(self._status_text, "Status: Select input device first")
            return
        if self.engine.get_current_output_device() is None:
            dpg.set_value(self._status_text, "Status: Select output device first")
            return
        
        if self.engine.start():
            dpg.set_value(self._status_text, "Status: Running")
            # Enable visualization
            self.graph.enable_visualization(buffer_size=64)
            self._visualization_enabled = True
        else:
            dpg.set_value(self._status_text, "Status: Failed - try different devices")
    
    def _on_audio_stop(self, sender=None, app_data=None):
        """Stop audio processing"""
        self.engine.stop()
        dpg.set_value(self._status_text, "Status: Stopped")
        # Disable visualization
        self.graph.disable_visualization()
        self._visualization_enabled = False
    
    def _update_waveform_visualizations(self):
        """Update waveform plots for all nodes"""
        if not self._visualization_enabled:
            return
        
        for node_id, plot_id in self._waveform_plots.items():
            viz_data = self.graph.get_visualization_data(node_id)
            if viz_data is not None:
                # Update the plot data
                # Find the line series in the plot
                plot_children = dpg.get_item_children(plot_id, slot=1)  # slot 1 is the plot area
                if plot_children:
                    axis_children = dpg.get_item_children(plot_children[0], slot=1)  # Y axis
                    if axis_children:
                        line_series = axis_children[0]  # First child should be the line series
                        x = list(range(len(viz_data)))
                        y = viz_data.tolist()
                        try:
                            dpg.set_value(line_series, (x, y))
                        except Exception:
                            # Fallback: try setting y only
                            try:
                                dpg.set_value(line_series, y)
                            except Exception:
                                pass
        dpg.set_value(self._input_meter, 0)
        dpg.set_value(self._output_meter, 0)
    
    def _on_new(self, sender=None, app_data=None):
        """Create a new empty graph"""
        self._on_audio_stop()
        
        # Clear UI nodes
        for dpg_node in self._node_ui_map.values():
            dpg.delete_item(dpg_node)
        self._node_ui_map.clear()
        self._attribute_map.clear()
        
        # Clear graph
        self.graph.clear()
        self._selected_node_id = None
        self._update_inspector()
    
    def _on_save(self, sender=None, app_data=None):
        """Save the current graph"""
        # Update node positions from UI
        for node_id, dpg_node in self._node_ui_map.items():
            node = self.graph.get_node(node_id)
            if node:
                pos = dpg.get_item_pos(dpg_node)
                node.position = tuple(pos)
        
        if HAS_TKINTER:
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            filepath = filedialog.asksaveasfilename(
                title="Save Graph",
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
                initialfile="graph.json"
            )
            root.destroy()
            if filepath:
                self.graph.save(filepath)
                dpg.set_value(self._status_text, f"Saved: {os.path.basename(filepath)}")
        else:
            with dpg.file_dialog(label="Save Graph", callback=self._do_save, width=600, height=400, default_filename="graph.json"):
                dpg.add_file_extension(".json")
    
    def _do_save(self, sender, app_data):
        """Callback for save file dialog (used when tkinter unavailable)"""
        if app_data.get('file_path_name'):
            self.graph.save(app_data['file_path_name'])
            dpg.set_value(self._status_text, f"Saved: {os.path.basename(app_data['file_path_name'])}")
    
    def _on_open(self, sender=None, app_data=None):
        """Open a saved graph"""
        if HAS_TKINTER:
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            filepath = filedialog.askopenfilename(
                title="Open Graph",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
            root.destroy()
            if filepath:
                self._do_open_file(filepath)
        else:
            with dpg.file_dialog(label="Open Graph", callback=self._do_open_callback, width=600, height=400):
                dpg.add_file_extension(".json")
    
    def _do_open_callback(self, sender, app_data):
        """Callback for open file dialog (when tkinter unavailable)"""
        if app_data.get('file_path_name'):
            self._do_open_file(app_data['file_path_name'])
    
    def _do_open_file(self, filepath: str):
        """Load a graph from filepath"""
        self._on_new()  # Clear current graph
        self.graph = AudioGraph.load(filepath, NODE_REGISTRY)
        self.engine.graph = self.graph
        for node in self.graph.get_all_nodes():
            self._create_ui_node(node)
        for conn in self.graph.get_connections():
            src_attr = dst_attr = None
            for attr_id, (node_id, is_output, param_name) in self._attribute_map.items():
                if node_id == conn.source_node_id and is_output:
                    src_attr = attr_id
                elif node_id == conn.target_node_id and not is_output and param_name == conn.target_parameter:
                    dst_attr = attr_id
            if src_attr and dst_attr:
                link_id = dpg.add_node_link(src_attr, dst_attr, parent=self._node_editor)
                link_key = (conn.source_node_id, conn.target_node_id, conn.target_parameter)
                self._link_ui_map[link_key] = link_id
        dpg.set_value(self._status_text, f"Loaded: {os.path.basename(filepath)}")
    
    def _on_exit(self, sender=None, app_data=None):
        """Exit the application"""
        self._on_audio_stop()
        dpg.stop_dearpygui()
    
    def _on_about(self, sender=None, app_data=None):
        """Show about dialog"""
        with dpg.window(
            label="About Lowkey",
            modal=True,
            width=400,
            height=200,
            pos=(500, 350)
        ):
            dpg.add_text("Lowkey - Node-Based Voice Processor")
            dpg.add_text("Version 0.1.0")
            dpg.add_spacer(height=20)
            dpg.add_text("A real-time audio processing application")
            dpg.add_text("with a visual node-based interface.")
            dpg.add_spacer(height=20)
            dpg.add_button(label="Close", callback=lambda: dpg.delete_item(dpg.last_container()))
    
    def _on_assign_macro(self, sender=None, app_data=None):
        """Assign current graph to a macro by selecting a saved graph file"""
        if HAS_TKINTER:
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            filepath = filedialog.askopenfilename(
                title="Select Graph File for Macro",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
            root.destroy()
            if filepath:
                try:
                    self._load_preset_file(filepath)
                    dpg.set_value(self._status_text, f"Macro loaded: {os.path.basename(filepath)}")
                except Exception as e:
                    dpg.set_value(self._status_text, f"Macro load failed: {str(e)}")
        else:
            with dpg.file_dialog(label="Select Graph for Macro", callback=self._do_assign_macro_callback, width=600, height=400):
                dpg.add_file_extension(".json")
    
    def _do_assign_macro_callback(self, sender, app_data):
        if app_data.get('file_path_name'):
            try:
                self._load_preset_file(app_data['file_path_name'])
                dpg.set_value(self._status_text, f"Macro loaded: {os.path.basename(app_data['file_path_name'])}")
            except Exception as e:
                dpg.set_value(self._status_text, f"Macro load failed: {str(e)}")
    
    def _on_load_macro(self, sender=None, app_data=None):
        """Load a macro (same as load preset for now)"""
        if HAS_TKINTER:
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            filepath = filedialog.askopenfilename(
                title="Load Macro",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
            root.destroy()
            if filepath:
                try:
                    self._load_preset_file(filepath)
                except Exception as e:
                    dpg.set_value(self._status_text, f"Macro load failed: {str(e)}")
        else:
            with dpg.file_dialog(label="Load Macro", callback=self._do_load_macro_callback, width=600, height=400):
                dpg.add_file_extension(".json")
    
    def _do_load_macro_callback(self, sender, app_data):
        if app_data.get('file_path_name'):
            try:
                self._load_preset_file(app_data['file_path_name'])
            except Exception as e:
                dpg.set_value(self._status_text, f"Macro load failed: {str(e)}")
    
    def _on_save_macro_slot(self, sender, app_data, user_data):
        """Save current graph to a macro slot (same as preset slot for now)"""
        slot_num = user_data
        macro_dir = os.path.join(os.path.dirname(__file__), "..", "..", "macros")
        os.makedirs(macro_dir, exist_ok=True)
        
        filepath = os.path.join(macro_dir, f"macro_{slot_num}.json")
        try:
            self.graph.save(filepath)
            dpg.set_value(self._status_text, f"Macro {slot_num} saved")
        except Exception as e:
            dpg.set_value(self._status_text, f"Macro save failed: {str(e)}")
    
    def _on_load_macro_slot(self, sender, app_data, user_data):
        """Load a macro from a slot"""
        slot_num = user_data
        macro_dir = os.path.join(os.path.dirname(__file__), "..", "..", "macros")
        filepath = os.path.join(macro_dir, f"macro_{slot_num}.json")
        
        if os.path.exists(filepath):
            try:
                self._load_preset_file(filepath)
            except Exception as e:
                dpg.set_value(self._status_text, f"Macro load failed: {str(e)}")
        else:
            dpg.set_value(self._status_text, f"No macro in slot {slot_num}")
    
    def _load_preset_file(self, filepath: str):
        """Load a preset file and recreate the UI"""
        # Stop audio processing during load
        was_running = self.engine.is_running()
        if was_running:
            self.engine.stop()
        
        # Load the graph
        self.graph = AudioGraph.load(filepath, NODE_REGISTRY)
        self.engine.graph = self.graph
        
        # Recreate UI nodes
        for node in self.graph.get_all_nodes():
            self._create_ui_node(node)
        
        # Recreate visual connections
        for conn in self.graph.get_connections():
            src_attr = dst_attr = None
            for attr_id, (node_id, is_output, param_name) in self._attribute_map.items():
                if node_id == conn.source_node_id and is_output:
                    src_attr = attr_id
                elif node_id == conn.target_node_id and not is_output and param_name == conn.target_parameter:
                    dst_attr = attr_id
            if src_attr and dst_attr:
                link_id = dpg.add_node_link(src_attr, dst_attr, parent=self._node_editor)
                link_key = (conn.source_node_id, conn.target_node_id, conn.target_parameter)
                self._link_ui_map[link_key] = link_id
        
        # Update inspector
        self._update_inspector()
        
        # Restart audio if it was running
        if was_running:
            self.engine.start()
        
        dpg.set_value(self._status_text, f"Loaded preset: {os.path.basename(filepath)}")
    
    def _on_bypass_toggle(self, sender=None, app_data=None):
        """Toggle between current graph and bypass macro"""
        bypass_path = os.path.join(os.path.dirname(__file__), "..", "..", "macros", "bypass.json")
        if os.path.exists(bypass_path):
            try:
                self._load_preset_file(bypass_path)
            except Exception as e:
                dpg.set_value(self._status_text, f"Bypass failed: {str(e)}")
        else:
            dpg.set_value(self._status_text, "Bypass macro not found")
    
    def run(self):
        """Run the application main loop"""
        dpg.show_viewport()
        # Set up frame callback for visualization updates
        dpg.set_frame_callback(1, self._frame_callback)
        dpg.start_dearpygui()
        self.cleanup()
    
    def _frame_callback(self):
        """Called every frame to update visualizations"""
        self._update_waveform_visualizations()
        # Schedule next callback
        dpg.set_frame_callback(dpg.get_frame_count() + 1, self._frame_callback)
    
    def cleanup(self):
        """Clean up resources"""
        self.engine.stop()
        dpg.destroy_context()
