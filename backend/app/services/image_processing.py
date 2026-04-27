import os
import cv2
import numpy as np
from datetime import datetime


class ImageProcessor:
    def __init__(self):
        pass

    def enhance_image(self, image_path, output_dir=None):
        try:
            img = cv2.imread(image_path)
            if img is None:
                return None

            enhanced = self._apply_enhancement_pipeline(img)

            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"enhanced_{timestamp}_{os.path.basename(image_path)}"
                output_path = os.path.join(output_dir, filename)
                cv2.imwrite(output_path, enhanced)
                return output_path
            else:
                base, ext = os.path.splitext(image_path)
                output_path = f"{base}_enhanced{ext}"
                cv2.imwrite(output_path, enhanced)
                return output_path

        except Exception as e:
            print(f"Image enhancement error: {e}")
            return None

    def _apply_enhancement_pipeline(self, img):
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        l_enhanced = clahe.apply(l)
        
        lab_enhanced = cv2.merge((l_enhanced, a, b))
        enhanced = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)
        
        denoised = cv2.bilateralFilter(enhanced, d=5, sigmaColor=75, sigmaSpace=75)
        
        kernel = np.array([[-1, -1, -1],
                          [-1, 9, -1],
                          [-1, -1, -1]])
        sharpened = cv2.filter2D(denoised, -1, kernel)
        
        return sharpened

    def segment_disease_region(self, image_path):
        try:
            img = cv2.imread(image_path)
            if img is None:
                return None, None

            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            
            lower_green = np.array([35, 40, 40])
            upper_green = np.array([90, 255, 255])
            
            lower_brown = np.array([10, 100, 20])
            upper_brown = np.array([30, 255, 200])
            
            lower_yellow = np.array([20, 100, 100])
            upper_yellow = np.array([40, 255, 255])

            mask_green = cv2.inRange(hsv, lower_green, upper_green)
            mask_brown = cv2.inRange(hsv, lower_brown, upper_brown)
            mask_yellow = cv2.inRange(hsv, lower_yellow, upper_yellow)
            
            leaf_mask = cv2.bitwise_or(mask_green, mask_brown)
            disease_mask = cv2.bitwise_or(mask_brown, mask_yellow)
            
            leaf_region = cv2.bitwise_and(img, img, mask=leaf_mask)
            disease_region = cv2.bitwise_and(img, img, mask=disease_mask)
            
            leaf_area = cv2.countNonZero(leaf_mask)
            disease_area = cv2.countNonZero(disease_mask)
            
            severity = (disease_area / leaf_area * 100) if leaf_area > 0 else 0

            return {
                'severity': round(severity, 2),
                'leaf_area': leaf_area,
                'disease_area': disease_area,
                'has_disease': disease_area > (leaf_area * 0.05)
            }, disease_region

        except Exception as e:
            print(f"Segmentation error: {e}")
            return None, None

    def resize_for_model(self, image_path, target_size=(224, 224)):
        try:
            img = cv2.imread(image_path)
            if img is None:
                return None

            resized = cv2.resize(img, target_size)
            
            base, ext = os.path.splitext(image_path)
            output_path = f"{base}_resized{ext}"
            cv2.imwrite(output_path, resized)
            
            return output_path

        except Exception as e:
            print(f"Resize error: {e}")
            return None

    def normalize_image(self, image_path):
        try:
            img = cv2.imread(image_path)
            if img is None:
                return None

            normalized = np.zeros(img.shape, dtype=np.float32)
            cv2.normalize(img, normalized, 0, 255, cv2.NORM_MINMAX)
            normalized = normalized.astype(np.uint8)

            base, ext = os.path.splitext(image_path)
            output_path = f"{base}_normalized{ext}"
            cv2.imwrite(output_path, normalized)
            
            return output_path

        except Exception as e:
            print(f"Normalization error: {e}")
            return None

    def detect_edges(self, image_path):
        try:
            img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if img is None:
                return None

            blurred = cv2.GaussianBlur(img, (5, 5), 0)
            edges = cv2.Canny(blurred, 50, 150)

            base, ext = os.path.splitext(image_path)
            output_path = f"{base}_edges{ext}"
            cv2.imwrite(output_path, edges)
            
            return output_path

        except Exception as e:
            print(f"Edge detection error: {e}")
            return None

    def rotate_image(self, image_path, angle):
        try:
            img = cv2.imread(image_path)
            if img is None:
                return None

            (h, w) = img.shape[:2]
            center = (w // 2, h // 2)
            
            matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
            
            cos = np.abs(matrix[0, 0])
            sin = np.abs(matrix[0, 1])
            new_w = int((h * sin) + (w * cos))
            new_h = int((h * cos) + (w * sin))
            
            matrix[0, 2] += (new_w / 2) - center[0]
            matrix[1, 2] += (new_h / 2) - center[1]
            
            rotated = cv2.warpAffine(img, matrix, (new_w, new_h))

            base, ext = os.path.splitext(image_path)
            output_path = f"{base}_rotated_{angle}{ext}"
            cv2.imwrite(output_path, rotated)
            
            return output_path

        except Exception as e:
            print(f"Rotation error: {e}")
            return None
