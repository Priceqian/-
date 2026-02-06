#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
导航逻辑模块 - 安卓版本

功能：
1. 基于规则的导航建议生成
2. 基于规则的语音指令生成
3. 纯程序逻辑判断，不依赖大模型API
"""

import logging
from typing import List, Dict, Any
from sensor_fusion import FusedObject

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class NavigationLogic:
    """导航逻辑类"""
    
    def __init__(self):
        """初始化导航逻辑"""
        # 安全距离阈值（厘米）
        self.SAFE_DISTANCE = 200  # 安全距离
        self.WARNING_DISTANCE = 100  # 警告距离
        self.DANGER_DISTANCE = 50   # 危险距离
        
        # 马达强度阈值
        self.MOTOR_INTENSITY_LOW = 80
        self.MOTOR_INTENSITY_MEDIUM = 150
        self.MOTOR_INTENSITY_HIGH = 255
        
        logger.info("导航逻辑模块初始化完成")
    
    def analyze_environment(self, fused_objects: List[FusedObject]) -> Dict[str, Any]:
        """
        基于融合对象分析环境
        
        参数：
            fused_objects: 融合后的对象列表
            
        返回：
            环境分析结果
        """
        logger.info("分析环境")
        
        # 初始化分析结果
        analysis = {
            "environment_overview": "",
            "navigation_suggestion": "",
            "safety_tips": "",
            "haptic_feedback": [],
            "danger_level": "safe"
        }
        
        # 检查各个方向的情况
        left_safe = True
        center_safe = True
        right_safe = True
        
        # 分析每个融合对象
        for obj in fused_objects:
            if obj.distance_cm < self.DANGER_DISTANCE:
                analysis["danger_level"] = "danger"
                analysis["safety_tips"] += f"前方{self._get_direction_name(obj.direction)}有{obj.label}，距离{obj.distance_cm}厘米，非常危险！"
            
            elif obj.distance_cm < self.WARNING_DISTANCE:
                if analysis["danger_level"] != "danger":
                    analysis["danger_level"] = "warning"
                analysis["safety_tips"] += f"前方{self._get_direction_name(obj.direction)}有{obj.label}，距离{obj.distance_cm}厘米，请注意。"
            
            # 判断各个方向的安全性
            if obj.direction < 2:  # 左侧
                left_safe = False
            elif obj.direction == 2:  # 正前
                center_safe = False
            elif obj.direction > 2:  # 右侧
                right_safe = False
        
        # 生成环境概览
        analysis["environment_overview"] = self._generate_environment_overview(fused_objects, left_safe, center_safe, right_safe)
        
        # 生成导航建议
        analysis["navigation_suggestion"] = self._generate_navigation_suggestion(left_safe, center_safe, right_safe, fused_objects)
        
        # 生成触觉反馈建议
        analysis["haptic_feedback"] = self._generate_haptic_feedback(fused_objects)
        
        logger.info(f"环境分析完成，危险等级: {analysis['danger_level']}")
        return analysis
    
    def _generate_environment_overview(self, fused_objects: List[FusedObject], left_safe: bool, center_safe: bool, right_safe: bool) -> str:
        """生成环境概览"""
        if not fused_objects:
            return "前方视野开阔，未检测到障碍物。"
        
        overview = "检测到"
        object_count = len(fused_objects)
        
        # 统计不同类型的物体
        object_types = {}
        for obj in fused_objects:
            if obj.label not in object_types:
                object_types[obj.label] = 0
            object_types[obj.label] += 1
        
        # 描述检测到的物体
        type_descriptions = []
        for obj_type, count in object_types.items():
            type_descriptions.append(f"{count}个{obj_type}")
        
        overview += "、".join(type_descriptions)
        
        # 描述位置
        positions = []
        if not left_safe:
            positions.append("左侧")
        if not center_safe:
            positions.append("正前方")
        if not right_safe:
            positions.append("右侧")
        
        if positions:
            overview += f"，分布在{'和'.join(positions)}。"
        else:
            overview += "。"
        
        return overview
    
    def _generate_navigation_suggestion(self, left_safe: bool, center_safe: bool, right_safe: bool, fused_objects: List[FusedObject]) -> str:
        """生成导航建议"""
        # 找到最近的障碍物
        nearest_obj = None
        min_distance = float('inf')
        
        for obj in fused_objects:
            if obj.distance_cm < min_distance:
                min_distance = obj.distance_cm
                nearest_obj = obj
        
        # 基于安全性生成建议
        if center_safe and left_safe and right_safe:
            return "前方安全，可以继续前进。"
        
        if not center_safe:
            if left_safe and right_safe:
                return "正前方有障碍物，建议向左或向右绕行。"
            elif left_safe:
                return "正前方和右侧有障碍物，建议向左绕行。"
            elif right_safe:
                return "正前方和左侧有障碍物，建议向右绕行。"
            else:
                return "前方、左侧和右侧都有障碍物，建议停止前进，等待障碍物移动或寻找其他路径。"
        
        if left_safe and center_safe and not right_safe:
            return "右侧有障碍物，建议向左绕行。"
        
        if right_safe and center_safe and not left_safe:
            return "左侧有障碍物，建议向右绕行。"
        
        return "请谨慎前行，注意周围障碍物。"
    
    def _generate_haptic_feedback(self, fused_objects: List[FusedObject]) -> List[Dict[str, Any]]:
        """生成触觉反馈建议"""
        feedback = []
        
        for obj in fused_objects:
            # 根据距离确定振动强度
            if obj.distance_cm < self.DANGER_DISTANCE:
                intensity = self.MOTOR_INTENSITY_HIGH
                pattern = "continuous"
            elif obj.distance_cm < self.WARNING_DISTANCE:
                intensity = self.MOTOR_INTENSITY_MEDIUM
                pattern = "intermittent"
            elif obj.distance_cm < self.SAFE_DISTANCE:
                intensity = self.MOTOR_INTENSITY_LOW
                pattern = "pulse"
            else:
                continue  # 距离太远，不需要触觉反馈
            
            # 根据方向确定马达位置
            motor_position = self._get_motor_position(obj.direction)
            
            feedback.append({
                "motor_position": motor_position,
                "intensity": intensity,
                "pattern": pattern,
                "object_label": obj.label,
                "distance_cm": obj.distance_cm
            })
        
        return feedback
    
    def _get_direction_name(self, direction: int) -> str:
        """获取方向名称"""
        direction_names = ["左前", "前左", "正前", "前右", "右前"]
        if 0 <= direction < len(direction_names):
            return direction_names[direction]
        return "未知方向"
    
    def _get_motor_position(self, direction: int) -> int:
        """获取马达位置（0-9）"""
        # 10个马达的布局：[左1, 左2, 左3, 前左, 正前, 前右, 右3, 右2, 右1, 备用]
        motor_mapping = {
            0: 0,  # 左前 -> 左1
            1: 1,  # 前左 -> 左2
            2: 3,  # 正前 -> 前左
            3: 4,  # 前右 -> 正前
            4: 6   # 右前 -> 右3
        }
        return motor_mapping.get(direction, 9)  # 默认使用备用马达
    
    def generate_voice_instructions(self, analysis_result: Dict[str, Any]) -> str:
        """
        基于环境分析结果生成语音导航指令
        
        参数：
            analysis_result: 环境分析结果
            
        返回：
            语音导航指令文本
        """
        logger.info("生成语音导航指令")
        
        # 获取导航建议
        navigation = analysis_result.get("navigation_suggestion", "")
        safety = analysis_result.get("safety_tips", "")
        
        # 生成语音指令
        if analysis_result.get("danger_level") == "danger":
            instruction = f"警告！{navigation} {safety} 请立即停止前进！"
        elif analysis_result.get("danger_level") == "warning":
            instruction = f"注意。{navigation} {safety}"
        else:
            instruction = navigation
        
        logger.info(f"语音指令生成完成: {instruction}")
        return instruction
    
    def generate_motor_commands(self, fused_objects: List[FusedObject]) -> List[int]:
        """
        基于融合对象生成马达控制指令
        
        参数：
            fused_objects: 融合后的对象列表
            
        返回：
            10个马达的强度值（0-255）
        """
        # 初始化10个马达
        motors = [0] * 10
        
        for obj in fused_objects:
            # 根据距离计算强度
            if obj.distance_cm < self.DANGER_DISTANCE:
                intensity = self.MOTOR_INTENSITY_HIGH
            elif obj.distance_cm < self.WARNING_DISTANCE:
                intensity = self.MOTOR_INTENSITY_MEDIUM
            elif obj.distance_cm < self.SAFE_DISTANCE:
                intensity = self.MOTOR_INTENSITY_LOW
            else:
                continue  # 距离太远，不需要振动
            
            # 获取马达位置
            motor_position = self._get_motor_position(obj.direction)
            
            # 设置马达强度（取最大值）
            motors[motor_position] = max(motors[motor_position], intensity)
        
        return motors
