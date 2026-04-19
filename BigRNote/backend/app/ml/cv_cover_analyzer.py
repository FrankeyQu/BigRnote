"""
CV封面分析模块
分析小红书封面图片的视觉质量
"""
from __future__ import annotations

import io
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
import logging

import cv2
from PIL import Image
import httpx

logger = logging.getLogger("bigrnote.cv")


@dataclass
class CoverAnalysisResult:
    """封面分析结果"""
    aspect_ratio: float = 0.0
    aspect_ratio_score: float = 0.0
    text_ratio: float = 0.0
    text_ratio_score: float = 0.0
    brightness: float = 0.5
    contrast: float = 0.5
    saturation: float = 0.5
    has_text: bool = False
    main_position: str = "unknown"
    face_detected: bool = False
    face_count: int = 0
    has_comparison: bool = False
    quality_score: float = 0.5
    attraction_score: float = 0.5
    authenticity_score: float = 0.5
    issues: List[str] = None
    suggestions: List[str] = None

    def __post_init__(self):
        if self.issues is None:
            self.issues = []
        if self.suggestions is None:
            self.suggestions = []

    def to_dict(self) -> Dict:
        return asdict(self)


class CoverVisionAnalyzer:
    """
    封面视觉分析器

    分析维度：
    1. 基础属性：比例、尺寸
    2. 文字检测：文字占比、文字位置
    3. 人脸检测：人脸数量、人脸位置
    4. 图像质量：亮度、对比度、饱和度
    5. 构图分析：重点位置、对比图检测
    """

    TARGET_RATIOS = {
        "3:4": (3, 4, 0.75),
        "4:3": (4, 3, 1.33),
        "1:1": (1, 1, 1.0),
        "9:16": (9, 16, 0.5625),
    }

    def __init__(self):
        self.face_cascade = None
        self._init_face_detector()

    def _init_face_detector(self):
        """初始化人脸检测器"""
        try:
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
        except Exception as e:
            logger.warning(f"人脸检测器初始化失败: {e}")

    async def analyze_from_url(self, image_url: str) -> CoverAnalysisResult:
        """从URL分析封面"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(image_url)
                response.raise_for_status()
                image_bytes = response.content

            return self.analyze_from_bytes(image_bytes)

        except Exception as e:
            logger.error(f"从URL分析封面失败: {e}")
            return self._default_result(error=str(e))

    def analyze_from_bytes(self, image_bytes: bytes) -> CoverAnalysisResult:
        """从字节数据分析封面"""
        try:
            img = Image.open(io.BytesIO(image_bytes))
            img_array = np.array(img)
            bgr_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

            return self._analyze(bgr_array, img.size)

        except Exception as e:
            logger.error(f"从字节分析封面失败: {e}")
            return self._default_result(error=str(e))

    def analyze_from_file(self, file_path: str) -> CoverAnalysisResult:
        """从文件分析封面"""
        try:
            img = cv2.imread(file_path)
            if img is None:
                return self._default_result(error="无法读取图片")

            pil_img = Image.open(file_path)
            return self._analyze(img, pil_img.size)

        except Exception as e:
            logger.error(f"从文件分析封面失败: {e}")
            return self._default_result(error=str(e))

    def _analyze(self, bgr_image: np.ndarray, size: Tuple[int, int]) -> CoverAnalysisResult:
        """执行封面分析"""
        result = CoverAnalysisResult()

        h, w = bgr_image.shape[:2]
        rgb_image = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB)

        result.aspect_ratio = round(w / h, 2)

        self._analyze_aspect_ratio(result, w, h)

        self._analyze_colors(result, bgr_image)

        text_regions = self._detect_text_regions(bgr_image)
        result.has_text = len(text_regions) > 0
        if text_regions:
            result.text_ratio = self._calculate_text_ratio(text_regions, w, h)
            self._analyze_text_position(result, text_regions, h)

        self._detect_faces(result, bgr_image)

        result.has_comparison = self._detect_comparison(bgr_image)

        self._calculate_quality_scores(result)

        self._generate_issues_and_suggestions(result)

        return result

    def _analyze_aspect_ratio(self, result: CoverAnalysisResult, w: int, h: int):
        """分析宽高比"""
        ratio = result.aspect_ratio

        best_ratio = self.TARGET_RATIOS["3:4"][2]
        diff = abs(ratio - best_ratio)

        if diff < 0.05:
            result.aspect_ratio_score = 100
        elif diff < 0.1:
            result.aspect_ratio_score = 90
        elif diff < 0.15:
            result.aspect_ratio_score = 75
        elif diff < 0.25:
            result.aspect_ratio_score = 60
        else:
            result.aspect_ratio_score = 40

    def _analyze_colors(self, result: CoverAnalysisResult, bgr_image: np.ndarray):
        """分析颜色属性"""
        hsv = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2HSV)

        result.brightness = round(np.mean(hsv[:, :, 2]) / 255, 2)
        result.saturation = round(np.mean(hsv[:, :, 1]) / 255, 2)

        gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
        result.contrast = round(np.std(gray) / 128, 2)

    def _detect_text_regions(self, bgr_image: np.ndarray) -> List[Dict]:
        """检测文字区域（简化版，使用颜色和边缘检测）"""
        h, w = bgr_image.shape[:2]
        text_regions = []

        gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)

        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        kernel = np.ones((3, 3), np.uint8)
        dilated = cv2.dilate(binary, kernel, iterations=2)

        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for contour in contours:
            x, y, cw, ch = cv2.boundingRect(contour)
            area = cw * ch

            if area > w * h * 0.001 and area < w * h * 0.5:
                aspect = cw / max(ch, 1)
                if 0.1 < aspect < 10:
                    text_regions.append({
                        "x": x, "y": y,
                        "width": cw, "height": ch,
                        "area": area,
                        "center_y_ratio": (y + ch / 2) / h
                    })

        return text_regions

    def _calculate_text_ratio(self, text_regions: List[Dict], w: int, h: int) -> float:
        """计算文字面积占比"""
        total_area = sum(r["area"] for r in text_regions)
        return round(total_area / (w * h), 3)

    def _analyze_text_position(self, result: CoverAnalysisResult, text_regions: List[Dict], h: int):
        """分析文字位置"""
        if not text_regions:
            result.main_position = "unknown"
            return

        avg_y_ratio = np.mean([r["center_y_ratio"] for r in text_regions])

        if avg_y_ratio < 0.35:
            result.main_position = "top"
        elif avg_y_ratio < 0.65:
            result.main_position = "middle"
        else:
            result.main_position = "bottom"

        if result.text_ratio < 0.33:
            result.text_ratio_score = 100
        elif result.text_ratio < 0.5:
            result.text_ratio_score = 80
        elif result.text_ratio < 0.7:
            result.text_ratio_score = 60
        else:
            result.text_ratio_score = 40

    def _detect_faces(self, result: CoverAnalysisResult, bgr_image: np.ndarray):
        """检测人脸"""
        if self.face_cascade is None:
            return

        try:
            gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
            )

            result.face_count = len(faces)
            result.face_detected = result.face_count > 0

        except Exception as e:
            logger.warning(f"人脸检测失败: {e}")

    def _detect_comparison(self, bgr_image: np.ndarray) -> bool:
        """检测是否有对比图"""
        h, w = bgr_image.shape[:2]

        left_region = bgr_image[:, :w//2]
        right_region = bgr_image[:, w//2:]

        left_std = np.std(left_region)
        right_std = np.std(right_region)

        color_diff = np.mean(np.abs(left_region.astype(float) - right_region.astype(float)))

        if color_diff > 30 and abs(left_std - right_std) < left_std * 0.5:
            return True

        return False

    def _calculate_quality_scores(self, result: CoverAnalysisResult):
        """计算综合质量分数"""
        brightness_score = 100 if 0.3 <= result.brightness <= 0.7 else 60
        contrast_score = 100 if result.contrast >= 0.3 else 70
        saturation_score = 100 if 0.2 <= result.saturation <= 0.8 else 75

        quality_base = (
            result.aspect_ratio_score * 0.3 +
            brightness_score * 0.2 +
            contrast_score * 0.2 +
            saturation_score * 0.15 +
            result.text_ratio_score * 0.15
        )

        result.quality_score = round(quality_base / 100, 2)

        attraction_factors = []
        if result.aspect_ratio == 0.75:
            attraction_factors.append(1.0)
        if result.has_text and result.main_position == "top":
            attraction_factors.append(0.9)
        if result.face_detected:
            attraction_factors.append(0.85)

        base_attraction = 0.5
        if attraction_factors:
            result.attraction_score = round(min(base_attraction + np.mean(attraction_factors) * 0.3, 1.0), 2)

        authenticity = 0.7
        if result.face_detected and result.face_count <= 2:
            authenticity += 0.15
        if not result.has_text or result.text_ratio < 0.3:
            authenticity += 0.1

        result.authenticity_score = round(min(authenticity, 1.0), 2)

    def _generate_issues_and_suggestions(self, result: CoverAnalysisResult):
        """生成问题和建议"""
        issues = []
        suggestions = []

        if result.aspect_ratio != 0.75:
            issues.append(f"封面比例不是最佳3:4，当前为{result.aspect_ratio}")
            suggestions.append("建议使用3:4竖版比例，可获得额外流量")

        if result.text_ratio > 0.33:
            issues.append(f"文字面积占比过高({result.text_ratio:.1%})")
            suggestions.append("文字面积不要超过封面的1/3")

        if result.main_position in ["middle", "bottom"]:
            issues.append("文字位置偏下，可能被头像遮挡")
            suggestions.append("将重要文字放在封面上半部分")

        if result.brightness < 0.3:
            issues.append("封面过暗")
            suggestions.append("适当提高亮度，增强视觉冲击力")

        if result.brightness > 0.7:
            issues.append("封面过亮")
            suggestions.append("适当降低亮度，避免过曝")

        if not result.face_detected and result.text_ratio > 0.1:
            issues.append("封面缺少人物元素")
            suggestions.append("考虑加入人脸，增加真实感和亲和力")

        if result.has_comparison:
            suggestions.append("对比图是有效的视觉呈现方式，可继续使用")

        result.issues = issues
        result.suggestions = suggestions

    def _default_result(self, error: str = "") -> CoverAnalysisResult:
        """返回默认结果"""
        return CoverAnalysisResult(
            issues=[f"封面分析失败: {error}"] if error else ["封面分析失败"],
            suggestions=["请确保图片可访问或使用本地图片"]
        )


class BatchCoverAnalyzer:
    """批量封面分析器"""

    def __init__(self):
        self.analyzer = CoverVisionAnalyzer()

    async def analyze_multiple(self, image_urls: List[str]) -> List[CoverAnalysisResult]:
        """批量分析多个封面"""
        import asyncio

        tasks = [self.analyzer.analyze_from_url(url) for url in image_urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"分析第{i+1}张图片失败: {result}")
                processed_results.append(self.analyzer._default_result(error=str(result)))
            else:
                processed_results.append(result)

        return processed_results

    def compare_covers(self, results: List[CoverAnalysisResult]) -> Dict:
        """对比多个封面"""
        if not results:
            return {}

        best_idx = max(
            range(len(results)),
            key=lambda i: results[i].quality_score
        )

        return {
            "total_covers": len(results),
            "best_index": best_idx,
            "best_score": results[best_idx].quality_score,
            "scores": [r.quality_score for r in results],
            "rankings": sorted(
                range(len(results)),
                key=lambda i: results[i].quality_score,
                reverse=True
            )
        }
