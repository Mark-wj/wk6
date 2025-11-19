
"""
Recyclable Item Classifier - Raspberry Pi Deployment
Edge AI prototype using TensorFlow Lite
"""

import numpy as np
import cv2
from PIL import Image
import time
import sys
import os

try:
    import tflite_runtime.interpreter as tflite
except ImportError:
    print("⚠️  tflite-runtime not found. Install with:")
    print("   pip3 install tflite-runtime")
    sys.exit(1)

class RecyclableClassifier:
    """TFLite classifier for recyclable items"""
    
    def __init__(self, model_path):
        self.interpreter = tflite.Interpreter(model_path=model_path)
        self.interpreter.allocate_tensors()
        
        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()
        
        self.input_shape = self.input_details[0]['shape']
        self.img_height = self.input_shape[1]
        self.img_width = self.input_shape[2]
        
        self.class_names = ['Cardboard', 'Glass', 'Metal', 'Paper', 'Plastic', 'Trash']
        
        print("✓ Model loaded on Raspberry Pi!")
        print(f"  Input shape: {self.input_shape}")
    
    def preprocess_image(self, image_path):
        img = Image.open(image_path).convert('RGB')
        img = img.resize((self.img_width, self.img_height))
        img_array = np.array(img, dtype=np.uint8)
        img_array = np.expand_dims(img_array, axis=0)
        return img_array
    
    def predict(self, image_path):
        input_data = self.preprocess_image(image_path)
        
        self.interpreter.set_tensor(self.input_details[0]['index'], input_data)
        
        start_time = time.time()
        self.interpreter.invoke()
        inference_time = (time.time() - start_time) * 1000
        
        output_data = self.interpreter.get_tensor(self.output_details[0]['index'])
        
        if self.output_details[0]['dtype'] == np.uint8:
            scale, zero_point = self.output_details[0]['quantization']
            output_data = scale * (output_data.astype(np.float32) - zero_point)
        
        predicted_class = np.argmax(output_data[0])
        confidence = output_data[0][predicted_class]
        
        return {
            'class': self.class_names[predicted_class],
            'confidence': float(confidence),
            'inference_time_ms': inference_time
        }

def run_camera_classification(model_path, camera_index=0):
    """Real-time classification using camera"""
    classifier = RecyclableClassifier(model_path)
    cap = cv2.VideoCapture(camera_index)
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    print("\n📷 Camera started!")
    print("   Press 'c' to capture and classify")
    print("   Press 'q' to quit")
    
    frame_count = 0
    classify_every = 15
    last_result = None
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        
        if frame_count % classify_every == 0:
            cv2.imwrite('temp_frame.jpg', frame)
            last_result = classifier.predict('temp_frame.jpg')
        
        if last_result:
            text = f"{last_result['class']}: {last_result['confidence']:.1%}"
            time_text = f"{last_result['inference_time_ms']:.0f}ms"
            
            cv2.rectangle(frame, (5, 5), (400, 80), (0, 0, 0), -1)
            cv2.putText(frame, text, (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.putText(frame, time_text, (10, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        cv2.imshow('Recyclable Classifier', frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('c'):
            cv2.imwrite('captured.jpg', frame)
            result = classifier.predict('captured.jpg')
            print(f"\n📸 Captured: {result['class']} ({result['confidence']:.2%})")
    
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    MODEL_PATH = 'recyclables_model.tflite'
    
    print("="*60)
    print("RECYCLABLE ITEM CLASSIFIER - RASPBERRY PI")
    print("="*60)
    
    if not os.path.exists(MODEL_PATH):
        print(f"\n❌ Error: {MODEL_PATH} not found!")
        print("Please ensure the model file is in the same directory.")
        sys.exit(1)
    
    run_camera_classification(MODEL_PATH, camera_index=0)
