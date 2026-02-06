#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
触感导航者 (Tactile Navigator) - 安卓版本主程序

功能：
1. 使用手机摄像头进行实时视频处理
2. 加载视觉模型并进行目标检测
3. 模拟传感器融合逻辑
4. 生成触觉反馈指令
5. 显示导航建议和安全提示
"""

import cv2
import numpy as np
import time
import sys
import os
from typing import List, Dict, Any

# 导入Kivy
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.camera import Camera
from kivy.uix.image import Image
from kivy.uix.scrollview import ScrollView
from kivy.graphics.texture import Texture
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import platform

# 导入自定义模块
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from sensor_fusion import SensorFusionEngine
from navigation_logic import NavigationLogic

class VisionProcessor:
    """视觉处理器 - 安卓版本"""
    def __init__(self):
        self.model_type = None
        self.confidence_threshold = 0.5
        self.nms_threshold = 0.4
        self.bg_subtractor = None
        
    def initialize(self):
        """初始化视觉处理器"""
        print("初始化视觉处理器...")
        
        try:
            # 使用运动检测作为主要方法
            self.model_type = "motion"
            self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
                history=500, varThreshold=16, detectShadows=True
            )
            
            print("✅ 视觉处理器初始化成功")
            return True
            
        except Exception as e:
            print(f"❌ 视觉处理器初始化失败: {e}")
            return False
    
    def get_detections(self, frame):
        """获取视觉检测结果"""
        detections = []
        
        try:
            if self.model_type == "motion" and self.bg_subtractor is not None:
                # 使用运动检测
                detections = self._detect_motion(frame)
            
        except Exception as e:
            print(f"视觉检测失败: {e}")
        
        return detections
    
    def _detect_motion(self, frame):
        """使用运动检测识别物体"""
        detections = []
        
        try:
            # 应用背景减除
            fg_mask = self.bg_subtractor.apply(frame)
            
            # 形态学操作
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
            
            # 查找轮廓
            contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            h, w = frame.shape[:2]
            
            for contour in contours:
                # 过滤小轮廓
                area = cv2.contourArea(contour)
                if area < 500:
                    continue
                
                # 获取边界框
                x, y, width, height = cv2.boundingRect(contour)
                bbox = [x, y, x + width, y + height]
                
                # 计算中心点
                center_x = (x + width / 2) / w
                center_y = (y + height / 2) / h
                
                # 确定方向
                direction = self._get_direction_from_center_x(center_x)
                
                # 估计距离
                distance_cm = self._estimate_distance_from_bbox(width, height)
                
                # 根据大小和位置确定物体类型
                label = self._classify_object(width, height, center_y)
                
                detections.append({
                    'label': label,
                    'bbox': bbox,
                    'confidence': 0.7,
                    'center_x': center_x,
                    'center_y': center_y,
                    'direction': direction,
                    'distance_cm': distance_cm
                })
            
        except Exception as e:
            print(f"运动检测失败: {e}")
        
        return detections
    
    def _get_direction_from_center_x(self, center_x):
        """根据中心点x坐标确定方向（0-4）"""
        if center_x < 0.2:
            return 0  # 左前
        elif center_x < 0.4:
            return 1  # 前左
        elif center_x < 0.6:
            return 2  # 正前
        elif center_x < 0.8:
            return 3  # 前右
        else:
            return 4  # 右前
    
    def _estimate_distance_from_bbox(self, width, height):
        """根据边界框大小估计距离"""
        # 简单的距离估计：物体越大，距离越近
        bbox_area = width * height
        max_area = 640 * 480  # 假设的最大面积
        
        # 距离估计（厘米）
        if bbox_area > max_area * 0.5:
            return 50  # 很近
        elif bbox_area > max_area * 0.3:
            return 100  # 近
        elif bbox_area > max_area * 0.1:
            return 150  # 中等
        else:
            return 200  # 远
    
    def _classify_object(self, width, height, center_y):
        """根据大小和位置分类物体"""
        bbox_area = width * height
        aspect_ratio = width / height if height > 0 else 1
        
        # 简单的分类逻辑
        if center_y > 0.7:
            return "floor_object"  # 地面物体
        elif aspect_ratio > 1.5:
            return "horizontal_object"  # 水平物体（如桌子、椅子）
        elif aspect_ratio < 0.7:
            return "vertical_object"  # 垂直物体（如人、柱子）
        else:
            return "unknown_object"  # 未知物体

class TactileNavigatorApp(App):
    """触感导航者应用"""
    
    def build(self):
        """构建应用界面"""
        # 设置窗口标题
        self.title = "触感导航者"
        
        # 主布局
        self.root = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        # 摄像头预览
        self.camera_layout = BoxLayout(orientation='vertical', size_hint=(1, 0.6))
        self.camera_label = Label(text='摄像头预览', size_hint=(1, 0.1))
        self.camera_image = Image(size_hint=(1, 0.9))
        self.camera_layout.add_widget(self.camera_label)
        self.camera_layout.add_widget(self.camera_image)
        self.root.add_widget(self.camera_layout)
        
        # 信息显示区域
        self.info_layout = BoxLayout(orientation='vertical', size_hint=(1, 0.4))
        
        # 融合信息
        self.fusion_label = Label(text='融合物体数: 0', size_hint=(1, 0.1), font_size='16sp')
        self.info_layout.add_widget(self.fusion_label)
        
        # 距离信息
        self.distance_label = Label(text='最近物体: 无', size_hint=(1, 0.1), font_size='16sp')
        self.info_layout.add_widget(self.distance_label)
        
        # 导航建议
        self.nav_label = Label(text='导航建议: 系统启动中...', size_hint=(1, 0.2), font_size='14sp')
        self.info_layout.add_widget(self.nav_label)
        
        # 安全提示
        self.safety_label = Label(text='安全提示: 请保持警惕', size_hint=(1, 0.2), font_size='14sp')
        self.info_layout.add_widget(self.safety_label)
        
        # 马达指令
        self.motor_label = Label(text='马达指令: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]', size_hint=(1, 0.1), font_size='14sp')
        self.info_layout.add_widget(self.motor_label)
        
        # 控制按钮
        self.button_layout = BoxLayout(orientation='horizontal', size_hint=(1, 0.1), spacing=10)
        self.start_button = Button(text='启动', size_hint=(0.5, 1))
        self.start_button.bind(on_press=self.start_detection)
        self.stop_button = Button(text='停止', size_hint=(0.5, 1))
        self.stop_button.bind(on_press=self.stop_detection)
        self.button_layout.add_widget(self.start_button)
        self.button_layout.add_widget(self.stop_button)
        self.root.add_widget(self.button_layout)
        
        # 初始化组件
        self.vision_processor = VisionProcessor()
        self.fusion_engine = SensorFusionEngine()
        self.navigation_logic = NavigationLogic()
        self.camera = None
        self.running = False
        self.frame_count = 0
        
        # 初始化视觉处理器
        if not self.vision_processor.initialize():
            print("视觉处理器初始化失败")
        
        # 启动定时器
        Clock.schedule_interval(self.update_camera, 1.0 / 30.0)  # 30 FPS
        
        return self.root
    
    def start_detection(self, instance):
        """启动检测"""
        print("启动检测...")
        self.running = True
        
        # 打开摄像头
        try:
            if platform == 'android':
                from kivy.uix.camera import Camera
                self.camera = Camera(index=0, resolution=(640, 480))
                self.camera.play = True
            else:
                import cv2
                self.camera = cv2.VideoCapture(0)
            
            print("✅ 摄像头启动成功")
            
        except Exception as e:
            print(f"❌ 摄像头启动失败: {e}")
            self.camera = None
    
    def stop_detection(self, instance):
        """停止检测"""
        print("停止检测...")
        self.running = False
        
        # 关闭摄像头
        if self.camera:
            if platform == 'android':
                self.camera.play = False
            else:
                import cv2
                self.camera.release()
            self.camera = None
        
        print("✅ 检测已停止")
    
    def update_camera(self, dt):
        """更新摄像头画面和处理检测"""
        if not self.running or self.camera is None:
            return
        
        try:
            # 获取摄像头画面
            if platform == 'android':
                # 安卓平台使用Kivy Camera
                texture = self.camera.texture
                if texture:
                    # 转换为OpenCV格式
                    frame = self.texture_to_frame(texture)
                else:
                    return
            else:
                # PC平台使用OpenCV
                ret, frame = self.camera.read()
                if not ret:
                    return
            
            self.frame_count += 1
            
            # 进行物体检测
            detections = self.vision_processor.get_detections(frame)
            
            # 模拟超声波数据
            ultrasonic_data = self._simulate_ultrasonic_data()
            
            # 传感器融合
            fused_objects = self.fusion_engine.fuse(detections, ultrasonic_data)
            
            # 生成触觉指令
            motor_command = self.navigation_logic.generate_motor_commands(fused_objects)
            
            # 基于规则的导航分析
            analysis_result = self.navigation_logic.analyze_environment(fused_objects)
            
            # 绘制检测结果
            frame = self._draw_detections(frame, detections)
            
            # 更新界面
            self._update_ui(frame, fused_objects, motor_command, analysis_result)
            
        except Exception as e:
            print(f"更新失败: {e}")
    
    def texture_to_frame(self, texture):
        """将Kivy纹理转换为OpenCV帧"""
        # 获取纹理数据
        buffer = texture.pixels
        # 转换为numpy数组
        frame = np.frombuffer(buffer, dtype=np.uint8)
        # 重塑为图像格式
        frame = frame.reshape((texture.height, texture.width, 4))
        # 转换为BGR格式
        frame = cv2.cvtColor(frame, cv2.COLOR_RGBA2BGR)
        return frame
    
    def _draw_detections(self, frame, detections):
        """绘制检测结果"""
        for det in detections:
            label = det.get('label', 'Unknown')
            bbox = det.get('bbox', [0, 0, 0, 0])
            confidence = det.get('confidence', 0.0)
            
            # 绘制边界框
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 0), 2)
            
            # 绘制标签和置信度
            label_text = f"{label} ({confidence:.2f})"
            cv2.putText(frame, label_text, (bbox[0], bbox[1]-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        return frame
    
    def _update_ui(self, frame, fused_objects, motor_command, analysis_result):
        """更新用户界面"""
        # 更新摄像头预览
        self._update_camera_image(frame)
        
        # 更新融合信息
        self.fusion_label.text = f'融合物体数: {len(fused_objects)}'
        
        # 更新距离信息
        if fused_objects:
            closest_obj = min(fused_objects, key=lambda x: x.distance_cm)
            self.distance_label.text = f'最近物体: {closest_obj.label} ({closest_obj.distance_cm}cm)'
        else:
            self.distance_label.text = '最近物体: 无'
        
        # 更新导航建议
        if analysis_result:
            nav_suggestion = analysis_result.get('navigation_suggestion', '')
            if nav_suggestion:
                self.nav_label.text = f'导航建议: {nav_suggestion}'
            
            # 更新安全提示
            safety_tips = analysis_result.get('safety_tips', '')
            if safety_tips:
                self.safety_label.text = f'安全提示: {safety_tips}'
        
        # 更新马达指令
        motor_str = str(motor_command)
        self.motor_label.text = f'马达指令: {motor_str}'
    
    def _update_camera_image(self, frame):
        """更新摄像头图像"""
        # 转换为Kivy纹理
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = cv2.flip(frame, 0)  # 垂直翻转
        texture = Texture.create(size=(frame.shape[1], frame.shape[0]), colorfmt='rgb')
        texture.blit_buffer(frame.flatten(), colorfmt='rgb', bufferfmt='ubyte')
        self.camera_image.texture = texture
    
    def _simulate_ultrasonic_data(self):
        """模拟超声波传感器数据"""
        # 模拟5个超声波传感器的距离数据（单位：厘米）
        # 格式：[左前, 前左, 正前, 前右, 右前]
        return [150, 200, 250, 180, 120]

if __name__ == "__main__":
    TactileNavigatorApp().run()
