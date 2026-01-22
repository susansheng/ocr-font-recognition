#!/usr/bin/env python3
"""
Font Recognition Web Application
Simple Flask app for OCR + Font Recognition
"""

from flask import Flask, request, jsonify, render_template, send_file
import os
import tempfile
import json
import traceback
from datetime import datetime
from ocr_font_pipeline import OCRFontPipeline
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()

# Allowed extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp'}

# Initialize pipeline (reuse across requests)
print("🚀 Initializing OCR + Font Recognition Pipeline...")
pipeline = OCRFontPipeline(lang='en')
print("✅ Pipeline ready!")


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Serve the main HTML page"""
    return render_template('index.html')


@app.route('/api/recognize', methods=['POST'])
def recognize():
    """
    API endpoint for font recognition

    Accepts: multipart/form-data with 'image' file
    Returns: JSON with OCR + font recognition results
    """
    global pipeline

    # Check if file is present
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400

    file = request.files['image']

    # Check if filename is empty
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    # Check file extension
    if not allowed_file(file.filename):
        return jsonify({
            'error': f'Invalid file type. Allowed: {", ".join(ALLOWED_EXTENSIONS)}'
        }), 400

    try:
        # Save uploaded file temporarily
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        temp_filename = f"{timestamp}_{filename}"
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
        file.save(temp_path)

        # Get language parameter (default: en)
        lang = request.form.get('lang', 'en')
        if lang != pipeline.lang:
            # Reinitialize if language changed
            pipeline = OCRFontPipeline(lang=lang)

        print(f"🔍 Processing: {filename} (lang={lang})")

        # Process image
        text_layers = pipeline.process(
            temp_path,
            visualize=True,
            save_json=False  # We'll return JSON directly
        )

        # Build response
        result = {
            'success': True,
            'image': filename,
            'timestamp': timestamp,
            'num_text_regions': len(text_layers),
            'text_layers': [layer.to_dict() for layer in text_layers]
        }

        # Store result paths for later retrieval
        base_name = os.path.splitext(temp_path)[0]
        annotated_path = f"{base_name}_annotated.png"
        result['annotated_image'] = os.path.basename(annotated_path)

        print(f"✅ Detected {len(text_layers)} text regions")

        return jsonify(result)

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        traceback.print_exc()
        return jsonify({
            'error': f'Processing failed: {str(e)}'
        }), 500

    finally:
        # Clean up original uploaded file
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except:
                pass


@app.route('/api/result/<filename>')
def get_result_image(filename):
    """Serve the annotated result image"""
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(file_path):
        return send_file(file_path, mimetype='image/png')
    else:
        return jsonify({'error': 'File not found'}), 404


@app.route('/api/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'pipeline_lang': pipeline.lang,
        'supported_fonts': len(pipeline.font_recognizer.config['classnames'])
    })


if __name__ == '__main__':
    # Create templates directory if not exists
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)

    # Get port from environment variable (for cloud deployment) or use 5000
    port = int(os.environ.get('PORT', 5000))

    print("\n" + "="*60)
    print("🌐 Font Recognition Web App")
    print("="*60)
    print(f"📍 Server: http://0.0.0.0:{port}")
    print(f"🔤 Supported fonts: {len(pipeline.font_recognizer.config['classnames'])}")
    print(f"🌍 Language: {pipeline.lang}")
    print("="*60 + "\n")

    # Run Flask app (disable debug to avoid reloader issues)
    app.run(debug=False, host='0.0.0.0', port=port, threaded=True)
