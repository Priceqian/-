#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
传感器融合核心模块 - 安卓版本

功能：
1. 坐标统一化：将视觉和超声波数据转换到统一坐标系
2. 数据关联与置信度计算：匹配视觉边界框与超声波扇区
3. 冲突裁决：解决不同传感器数据的冲突
4. 生成融合后的障碍物列表
"""

import numpy as np

class FusedObject:
    """融合后的物体对象"""
    def __init__(self, label, direction, distance_cm, confidence):
        self.label = label  # 物体类别
        self.direction = direction  # 方位索引（0-4对应左前到右前）
        self.distance_cm = distance_cm  # 距离（厘米）
        self.confidence = confidence  # 置信度（0-1）
    
    def __repr__(self):
        return f"FusedObject(label='{self.label}', direction={self.direction}, distance={self.distance_cm}cm, confidence={self.confidence:.2f})"

class SensorFusionEngine:
    """传感器融合引擎"""
    def __init__(self):
        # 传感器配置
        self.num_ultrasonic = 5  # 超声波传感器数量
        self.num_motors = 10  # 马达数量
        
        # 超声波传感器布局角度（度）
        # 相对于正前方的角度偏移
        self.ultrasonic_angles = [-60, -30, 0, 30, 60]  # [左前, 前左, 正前, 前右, 右前]
        
        # 视觉区域到超声波扇区的映射
        # 将水平视野划分为5个扇区，对应5个超声波传感器
        self.vision_sectors = [
            (-1.0, -0.6),  # 左前扇区
            (-0.6, -0.2),  # 前左扇区
            (-0.2, 0.2),   # 正前扇区
            (0.2, 0.6),    # 前右扇区
            (0.6, 1.0)     # 右前扇区
        ]
        
        # 传感器权重
        self.vision_weight = 0.6  # 视觉传感器权重
        self.ultrasonic_weight = 0.4  # 超声波传感器权重
    
    def fuse(self, visual_list, ultrasonic_list):
        """
        融合视觉检测和超声波距离数据
        
        参数：
            visual_list: 视觉检测列表，每个元素包含label、center_x等字段
            ultrasonic_list: 超声波距离列表，长度为5
            
        返回：
            融合后的物体列表
        """
        fused_objects = []
        
        try:
            # 1. 处理视觉数据
            visual_sector_objects = self._process_visual_data(visual_list)
            
            # 2. 处理超声波数据
            ultrasonic_sector_objects = self._process_ultrasonic_data(ultrasonic_list)
            
            # 3. 融合扇区数据
            for sector_idx in range(self.num_ultrasonic):
                # 获取当前扇区的视觉和超声波对象
                visual_obj = visual_sector_objects.get(sector_idx)
                ultrasonic_dist = ultrasonic_sector_objects.get(sector_idx)
                
                # 融合处理
                if visual_obj and ultrasonic_dist:
                    # 两者都有数据，进行融合
                    fused_obj = self._fuse_sector_data(visual_obj, ultrasonic_dist, sector_idx)
                    if fused_obj:
                        fused_objects.append(fused_obj)
                elif visual_obj:
                    # 只有视觉数据
                    # 使用默认距离估计
                    distance = self._estimate_distance_from_vision(visual_obj)
                    confidence = visual_obj.get('confidence', 0.5) * self.vision_weight
                    
                    fused_obj = FusedObject(
                        label=visual_obj.get('label', 'Unknown'),
                        direction=sector_idx,
                        distance_cm=distance,
                        confidence=confidence
                    )
                    fused_objects.append(fused_obj)
                elif ultrasonic_dist:
                    # 只有超声波数据
                    # 使用默认标签
                    confidence = self.ultrasonic_weight
                    
                    fused_obj = FusedObject(
                        label='obstacle',
                        direction=sector_idx,
                        distance_cm=ultrasonic_dist,
                        confidence=confidence
                    )
                    fused_objects.append(fused_obj)
            
            print(f"✅ 传感器融合完成，融合对象数量: {len(fused_objects)}")
            return fused_objects
            
        except Exception as e:
            print(f"❌ 传感器融合失败: {e}")
            return []
    
    def _process_visual_data(self, visual_list):
        """处理视觉数据，按扇区分组"""
        sector_objects = {}
        
        for obj in visual_list:
            center_x = obj.get('center_x', 0.5)
            sector_idx = self._get_sector_from_center_x(center_x)
            
            # 选择置信度最高的对象
            if sector_idx not in sector_objects or obj.get('confidence', 0) > sector_objects[sector_idx].get('confidence', 0):
                sector_objects[sector_idx] = obj
        
        return sector_objects
    
    def _process_ultrasonic_data(self, ultrasonic_list):
        """处理超声波数据，按扇区分组"""
        sector_objects = {}
        
        for idx, distance in enumerate(ultrasonic_list):
            if distance > 0 and distance < 500:  # 有效距离范围
                sector_objects[idx] = distance
        
        return sector_objects
    
    def _fuse_sector_data(self, visual_obj, ultrasonic_dist, sector_idx):
        """融合单个扇区的视觉和超声波数据"""
        try:
            # 计算融合距离
            # 使用加权平均
            vision_distance = self._estimate_distance_from_vision(visual_obj)
            fused_distance = (vision_distance * self.vision_weight + ultrasonic_dist * self.ultrasonic_weight)
            
            # 计算融合置信度
            vision_confidence = visual_obj.get('confidence', 0.5)
            fused_confidence = (vision_confidence * self.vision_weight + 0.8 * self.ultrasonic_weight)
            
            # 创建融合对象
            fused_obj = FusedObject(
                label=visual_obj.get('label', 'Unknown'),
                direction=sector_idx,
                distance_cm=int(fused_distance),
                confidence=min(fused_confidence, 1.0)
            )
            
            return fused_obj
            
        except Exception as e:
            print(f"❌ 扇区数据融合失败: {e}")
            return None
    
    def _get_sector_from_center_x(self, center_x):
        """根据中心点x坐标确定扇区索引"""
        for sector_idx, (start, end) in enumerate(self.vision_sectors):
            if start <= center_x < end:
                return sector_idx
        return 2  # 默认正前扇区
    
    def _estimate_distance_from_vision(self, visual_obj):
        """根据视觉对象估计距离"""
        # 简单的距离估计：基于边界框大小
        bbox = visual_obj.get('bbox', [0, 0, 0, 0])
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        bbox_area = width * height
        
        # 假设最大面积为640*480
        max_area = 640 * 480
        
        # 距离估计（厘米）
        if bbox_area > max_area * 0.5:
            return 50  # 很近
        elif bbox_area > max_area * 0.3:
            return 100  # 近
        elif bbox_area > max_area * 0.1:
            return 150  # 中等
        else:
            return 200  # 远
