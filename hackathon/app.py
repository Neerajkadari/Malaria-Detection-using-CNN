import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['TF_USE_LEGACY_KERAS'] = '1'

import tensorflow as tf
from tensorflow.keras.models import load_model, Model
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
import cv2
import numpy as np
import time
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'hackathon_super_secret'
UPLOAD_FOLDER = 'uploads/'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Load the model globally
try:
    model = load_model('model/CNN.h5', compile=False)
except Exception as e:
    model = None
    print("Error loading model:", e)

classes = {0: 'Parasitized', 1: 'Uninfected'}

# Mock Database for Statistics
app_stats = {
    'total_samples': 0,
    'infected': 0,
    'uninfected': 0,
    'processing_times': []
}

def get_gradcam_heatmap(img_array, model, last_conv_layer_name="conv2d_11"):
    try:
        grad_model = Model(
            inputs=[model.inputs],
            outputs=[model.get_layer(last_conv_layer_name).output, model.output]
        )
        with tf.GradientTape() as tape:
            last_conv_layer_output, preds = grad_model(img_array)
            pred_index = tf.argmax(preds[0])
            class_channel = preds[:, pred_index]

        grads = tape.gradient(class_channel, last_conv_layer_output)
        pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
        
        last_conv_layer_output = last_conv_layer_output[0]
        heatmap = last_conv_layer_output @ pooled_grads[..., tf.newaxis]
        heatmap = tf.squeeze(heatmap)
        
        # ReLU and normalization
        heatmap = tf.maximum(heatmap, 0)
        max_val = tf.math.reduce_max(heatmap)
        if max_val != 0:
            heatmap = heatmap / max_val
        return heatmap.numpy()
    except Exception as e:
        print("Grad-CAM Error:", e)
        return None

def overlay_heatmap(img_path, heatmap, save_path, alpha=0.4):
    img = cv2.imread(img_path)
    if heatmap is None:
        cv2.imwrite(save_path, img)
        return
    heatmap = cv2.resize(heatmap, (img.shape[1], img.shape[0]))
    heatmap = np.uint8(255 * heatmap)
    heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
    superimposed_img = cv2.addWeighted(heatmap, alpha, img, 1 - alpha, 0)
    cv2.imwrite(save_path, superimposed_img)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
            
        if file:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

            # Record start time
            start_time = time.time()

            # Preprocess Image
            img = cv2.imread(filepath)
            img_resized = cv2.resize(img, (50, 50))
            img_array = img_resized.reshape(-1, 50, 50, 3)
            img_array = img_array / 255.0

            # Predict
            if model:
                prd = model.predict(img_array)
                confidence = np.amax(prd) * 100
                index = prd.argmax()
                result = classes[index]
                
                # Grad-CAM
                heatmap = get_gradcam_heatmap(img_array, model)
                heatmap_filename = 'heatmap_' + filename
                heatmap_path = os.path.join(app.config['UPLOAD_FOLDER'], heatmap_filename)
                overlay_heatmap(filepath, heatmap, heatmap_path)

                # Time stats
                processing_time = round(time.time() - start_time, 3)

                # Update stats
                app_stats['total_samples'] += 1
                app_stats['processing_times'].append(processing_time)
                if index == 0:
                    app_stats['infected'] += 1
                else:
                    app_stats['uninfected'] += 1
                    
                # Recommendation Logic
                if index == 0:
                    recommendation = {
                        "action": "Immediate Confirmatory Test",
                        "details": "High likelihood of malaria parasite detection. Recommend immediate confirmatory RDT or expert review.",
                        "risk": "High"
                    }
                else:
                    recommendation = {
                        "action": "Routine Monitoring",
                        "details": "No parasites detected. Proceed with routine monitoring. If symptoms persist, repeat blood smear test.",
                        "risk": "Low"
                    }

                return render_template('result.html', 
                                       orig_image=filename, 
                                       heatmap_image=heatmap_filename,
                                       prediction=result,
                                       confidence=round(confidence, 2),
                                       proc_time=processing_time,
                                       recommendation=recommendation)
            else:
                flash("Model not loaded properly!")
                return redirect(url_for('home'))

    return render_template('predict.html')

@app.route('/roi')
def roi():
    return render_template('roi.html')

@app.route('/stats')
def stats():
    avg_time = sum(app_stats['processing_times']) / len(app_stats['processing_times']) if app_stats['processing_times'] else 0
    # Assuming manual screening takes about 900 seconds (15 mins) on average
    manual_time_saved = app_stats['total_samples'] * 900 - sum(app_stats['processing_times'])
    
    return render_template('stats.html', 
                           stats=app_stats, 
                           avg_time=round(avg_time, 2),
                           time_saved=round(manual_time_saved / 60, 2))  # in minutes

@app.route('/cost-breakdown')
def cost_breakdown():
    return render_template('cost_breakdown.html')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
