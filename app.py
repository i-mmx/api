import os
import io
import base64
import time
from flask import Flask, request, jsonify
from gradio_client import Client
from PIL import Image

app = Flask(__name__)

# --- إعدادات المعلم ---
DEV_CHANNEL = "https://t.me/ULTRA_CODE_1"
# نستخدم نسخة Schnell لأنها الأسرع والأفضل للـ API المجاني
GEN_SPACE = "black-forest-labs/FLUX.1-schnell"

print("⏳ جاري تشغيل محركات Gradio... قد يستغرق الاتصال الأول لحظات")
try:
    client = Client(GEN_SPACE)
    print(f"✅ تم الاتصال بنجاح بـ {GEN_SPACE}")
except Exception as e:
    print(f"❌ فشل الاتصال الأولي: {e}")

def get_base64_and_clean(temp_path):
    """تحويل الصورة لـ Base64 وحذف الملف المؤقت فوراً"""
    try:
        with Image.open(temp_path) as img:
            buffered = io.BytesIO()
            img.save(buffered, format="PNG") # حفظ بأعلى جودة PNG
            img_str = base64.b64encode(buffered.getvalue()).decode('utf-8')
        
        # حذف الملف الفعلي من السيرفر فوراً لتوفير المساحة
        if os.path.exists(temp_path):
            os.remove(temp_path)
            
        return f"data:image/png;base64,{img_str}"
    except Exception as e:
        print(f"Error in processing: {e}")
        return None

@app.route('/')
def home():
    return jsonify({
        "status": "Online",
        "developer": DEV_CHANNEL,
        "engine": "Gradio-Flux-Bridge"
    })

@app.route('/generate', methods=['GET', 'POST'])
def generate():
    start_time = time.time()
    
    # استلام البيانات
    data = request.json if request.method == 'POST' else request.args
    prompt = data.get('prompt')
    width = int(data.get('width', 1024))
    height = int(data.get('height', 1024))

    if not prompt:
        return jsonify({"status": "error", "developer": DEV_CHANNEL, "message": "Missing prompt"}), 400

    try:
        # الاتصال بـ Gradio Space (طريقتك المفضلة)
        result = client.predict(
            prompt=prompt,
            seed=0,
            randomize_seed=True,
            width=width,
            height=height,
            num_inference_steps=4,
            api_name="/predict"
        )
        
        # المسار المؤقت للصورة
        temp_file = result[0] if isinstance(result, (list, tuple)) else result
        
        # تحويل لـ Base64 وتنظيف السيرفر
        image_link = get_base64_and_clean(temp_file)
        
        if not image_link:
            raise Exception("Failed to process image bytes")

        execution_time = round(time.time() - start_time, 2)

        return jsonify({
            "status": "success",
            "developer": DEV_CHANNEL,
            "data": {
                "image_link": image_link,
                "prompt": prompt,
                "execution_time": f"{execution_time}s",
                "info": "Image returned as Base64 Data URL. No storage used."
            }
        })

    except Exception as e:
        return jsonify({
            "status": "error",
            "developer": DEV_CHANNEL,
            "message": str(e)
        }), 500

if __name__ == '__main__':
    # بورت 10000 هو الافتراضي لـ Render
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
