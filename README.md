# 🌾 Crop Price Prediction – Farmer Friendly Web App

A **farmer-friendly crop price prediction system** built using **Machine Learning and Python**, designed to help farmers understand **expected crop prices** and make better selling decisions.

The project uses historical mandi (market) data and provides predictions through an easy-to-use **Streamlit web application**.

---

## 🎯 Problem Statement

Farmers often sell crops without knowing future market prices, which can lead to losses.  
This project aims to:

- Provide **price prediction insights**
- Reduce dependency on middlemen
- Support **data-driven decision making** for farmers

---

## 💡 Solution Overview

- Historical crop price data is collected and processed
- A **Machine Learning model** is trained on cleaned data
- A **farmer-friendly web app** allows users to:
  - Select crop & market
  - View predicted prices
  - Understand trends easily

---

## 🛠 Technologies Used

- **Python**
- **Pandas & NumPy**
- **Scikit-learn (ML models)**
- **Streamlit (Web App)**
- **Matplotlib / Seaborn (Visualization)**

---

## 📂 Project Structure

Crop-Price-Prediction-Farmer-Friendly/
│
├── data/
│ └── sample_prices.csv # Sample dataset (small size)
│
├── models/
│ └── crop_price_model.pkl # Trained ML model (local use)
│
├── src/
│ ├── data_loader.py # Data loading & preprocessing
│ └── train_light_model.py # Model training script
│
├── farmer_friendly_app.py # Streamlit web application
├── requirements.txt
├── README.md
├── .gitignore
│
├── failed_dates.log # Log file (ignored in GitHub)
├── processed_dates.log # Log file (ignored in GitHub)
└── mp_variety_prices_history.csv # Full dataset (NOT for GitHub)


---

## ⚙️ How to Run the Project (Locally)

### 1️⃣ Create Virtual Environment
```bash
python -m venv venv

2️⃣ Activate Environment

Windows

venv\Scripts\activate

3️⃣ Install Dependencies

pip install -r requirements.txt

4️⃣ Train the Model (Optional)

python src/train_light_model.py

This will generate:

models/crop_price_model.pkl

5️⃣ Run Farmer-Friendly Web App 🚜
streamlit run farmer_friendly_app.py

The app will open automatically in your browser.


📊 Dataset Information

Source: Government mandi data (AGMARKNET / data.gov.in)
Type: Crop-wise historical price data

Note:
Full dataset is not uploaded due to large size
Only a sample CSV is included for reference


🌱 Features

Simple and farmer-friendly UI
Crop & market based prediction
Fast price estimation
Lightweight ML model
Easy local deployment

🚀 Future Enhancements

Multi-language support (Hindi)
Online deployment (Streamlit Cloud)
Weather-based price impact
More advanced ML models
Mobile-first UI design


👨‍💻 Author
Yuvraj Singh Rathore
CSE (AI & ML) Student
Machine Learning & Data Science Enthusiast

⭐ If you find this project useful, feel free to star the repository!
