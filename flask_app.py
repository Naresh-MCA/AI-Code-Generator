from flask import Flask, request, jsonify
from transformers import BertTokenizer, BertForSequenceClassification
import torch
import os
import pandas as pd
from sklearn.preprocessing import LabelEncoder

# Initialize Flask app
app = Flask(__name__)

# Load the fine-tuned model and tokenizer
model_path = "bert-code-error-classifier"
tokenizer = BertTokenizer.from_pretrained(model_path)
model = BertForSequenceClassification.from_pretrained(model_path)

# Load the label encoder used during training
le = LabelEncoder()
le.fit(["no_error", "syntax_error", "runtime_error", "compilation_error"])  # Update based on your label classes

# Function to make predictions
def predict_error(code, language):
    # Combine code and language as input for the model
    text = f"{language}:\n{code}"
    
    # Tokenize the input
    inputs = tokenizer(text, padding="max_length", truncation=True, max_length=128, return_tensors="pt")
    
    # Make prediction
    model.eval()
    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits
        prediction = torch.argmax(logits, dim=1).item()
    
    # Get the label from the prediction
    predicted_label = le.inverse_transform([prediction])[0]
    return predicted_label

# Home route
@app.route('/')
def home():
    return "Welcome to the Code Error Classification API!"

# Prediction route
@app.route('/predict', methods=['POST'])
def predict():
    try:
        # Get JSON data from the request
        data = request.get_json()
        
        # Extract 'code' and 'language' from the input
        code = data['code']
        language = data['language']
        
        # Predict the error type
        prediction = predict_error(code, language)
        
        # Return the prediction as JSON
        return jsonify({
            'predicted_error': prediction
        })
    
    except Exception as e:
        return jsonify({
            'error': str(e)
        }), 400

# Run the Flask app
if __name__ == '__main__':
    app.run(debug=True)
