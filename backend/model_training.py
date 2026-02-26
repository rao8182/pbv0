"""
PashuBazaar ML Price Prediction Engine
Model Training Module
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import cross_val_score, KFold, train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import lightgbm as lgb
import pickle
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from data_preprocessing import (
    load_and_flatten_data, 
    prepare_features, 
    get_feature_columns,
    LACTATION_STAGES,
    BYAAT_ORDER,
    MILK_CAPACITY_ORDER,
    MONTHS
)


class CattlePriceModel:
    """
    LightGBM-based cattle price prediction model.
    """
    
    def __init__(self):
        self.model = None
        self.encoders = None
        self.feature_columns = get_feature_columns()
        self.feature_importance = None
        self.metrics = {}
        
    def train(self, X: pd.DataFrame, y: pd.Series, params: dict = None):
        """
        Train the LightGBM model with cross-validation.
        """
        if params is None:
            params = {
                'objective': 'regression',
                'metric': 'rmse',
                'boosting_type': 'gbdt',
                'num_leaves': 31,
                'learning_rate': 0.05,
                'feature_fraction': 0.9,
                'bagging_fraction': 0.8,
                'bagging_freq': 5,
                'verbose': -1,
                'n_estimators': 500,
                'early_stopping_rounds': 50,
                'random_state': 42
            }
        
        # Split for validation
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Create datasets
        train_data = lgb.Dataset(X_train, label=y_train)
        val_data = lgb.Dataset(X_val, label=y_val, reference=train_data)
        
        # Train model
        self.model = lgb.train(
            params,
            train_data,
            valid_sets=[train_data, val_data],
            valid_names=['train', 'valid'],
            callbacks=[lgb.log_evaluation(period=100)]
        )
        
        # Store feature importance
        self.feature_importance = dict(zip(
            self.feature_columns,
            self.model.feature_importance(importance_type='gain')
        ))
        
        # Calculate metrics
        y_pred_train = self.model.predict(X_train)
        y_pred_val = self.model.predict(X_val)
        
        self.metrics = {
            'train_mae': mean_absolute_error(y_train, y_pred_train),
            'train_rmse': np.sqrt(mean_squared_error(y_train, y_pred_train)),
            'train_r2': r2_score(y_train, y_pred_train),
            'val_mae': mean_absolute_error(y_val, y_pred_val),
            'val_rmse': np.sqrt(mean_squared_error(y_val, y_pred_val)),
            'val_r2': r2_score(y_val, y_pred_val)
        }
        
        return self.metrics
    
    def cross_validate(self, X: pd.DataFrame, y: pd.Series, n_folds: int = 5):
        """
        Perform k-fold cross-validation.
        """
        kfold = KFold(n_splits=n_folds, shuffle=True, random_state=42)
        
        mae_scores = []
        rmse_scores = []
        r2_scores = []
        
        for fold, (train_idx, val_idx) in enumerate(kfold.split(X)):
            X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
            
            # Train temporary model
            train_data = lgb.Dataset(X_train, label=y_train)
            val_data = lgb.Dataset(X_val, label=y_val)
            
            temp_model = lgb.train(
                {
                    'objective': 'regression',
                    'metric': 'rmse',
                    'boosting_type': 'gbdt',
                    'num_leaves': 31,
                    'learning_rate': 0.05,
                    'verbose': -1,
                    'n_estimators': 300
                },
                train_data,
                valid_sets=[val_data],
                callbacks=[lgb.log_evaluation(period=0)]
            )
            
            y_pred = temp_model.predict(X_val)
            
            mae_scores.append(mean_absolute_error(y_val, y_pred))
            rmse_scores.append(np.sqrt(mean_squared_error(y_val, y_pred)))
            r2_scores.append(r2_score(y_val, y_pred))
        
        cv_results = {
            'mae_mean': np.mean(mae_scores),
            'mae_std': np.std(mae_scores),
            'rmse_mean': np.mean(rmse_scores),
            'rmse_std': np.std(rmse_scores),
            'r2_mean': np.mean(r2_scores),
            'r2_std': np.std(r2_scores)
        }
        
        return cv_results
    
    def predict_price(self, features: dict) -> float:
        """
        Predict price for a single state.
        
        Args:
            features: dict with keys matching feature_columns
            
        Returns:
            Predicted price
        """
        if self.model is None:
            raise ValueError("Model not trained yet")
        
        # Create feature vector
        X = pd.DataFrame([features])[self.feature_columns]
        
        return self.model.predict(X)[0]
    
    def predict_batch(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict prices for multiple states.
        """
        if self.model is None:
            raise ValueError("Model not trained yet")
        
        return self.model.predict(X[self.feature_columns])
    
    def save(self, output_dir: str):
        """
        Save trained model and metadata.
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Save model
        self.model.save_model(str(output_path / 'price_model.txt'))
        
        # Save metadata
        metadata = {
            'feature_columns': self.feature_columns,
            'feature_importance': self.feature_importance,
            'metrics': self.metrics
        }
        with open(output_path / 'model_metadata.json', 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"Model saved to {output_path}")
    
    def load(self, model_dir: str):
        """
        Load trained model from disk.
        """
        model_path = Path(model_dir)
        
        # Load model
        self.model = lgb.Booster(model_file=str(model_path / 'price_model.txt'))
        
        # Load metadata
        with open(model_path / 'model_metadata.json', 'r') as f:
            metadata = json.load(f)
        
        self.feature_columns = metadata['feature_columns']
        self.feature_importance = metadata['feature_importance']
        self.metrics = metadata['metrics']
        
        print(f"Model loaded from {model_path}")


def plot_feature_importance(model: CattlePriceModel, output_path: str):
    """
    Plot and save feature importance chart.
    """
    importance = model.feature_importance
    
    # Sort by importance
    sorted_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)
    features, values = zip(*sorted_features)
    
    plt.figure(figsize=(10, 6))
    plt.barh(range(len(features)), values, color='#2F855A')
    plt.yticks(range(len(features)), features)
    plt.xlabel('Feature Importance (Gain)')
    plt.title('Cattle Price Prediction - Feature Importance')
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()
    
    print(f"Feature importance plot saved to {output_path}")


def main():
    """
    Main training pipeline.
    """
    # Load data
    csv_path = Path(__file__).parent / 'data' / 'cattle_prices.csv'
    output_dir = Path(__file__).parent / 'ml_model'
    
    print("=" * 60)
    print("PashuBazaar ML Model Training")
    print("=" * 60)
    
    print("\n1. Loading and preprocessing data...")
    df_long = load_and_flatten_data(csv_path)
    df_prepared, encoders = prepare_features(df_long)
    
    print(f"   Total samples: {len(df_prepared)}")
    print(f"   Features: {get_feature_columns()}")
    
    # Prepare X and y
    feature_cols = get_feature_columns()
    X = df_prepared[feature_cols]
    y = df_prepared['price']
    
    print("\n2. Cross-validation...")
    model = CattlePriceModel()
    cv_results = model.cross_validate(X, y, n_folds=5)
    
    print(f"   5-Fold CV Results:")
    print(f"   MAE:  ₹{cv_results['mae_mean']:,.0f} ± ₹{cv_results['mae_std']:,.0f}")
    print(f"   RMSE: ₹{cv_results['rmse_mean']:,.0f} ± ₹{cv_results['rmse_std']:,.0f}")
    print(f"   R²:   {cv_results['r2_mean']:.4f} ± {cv_results['r2_std']:.4f}")
    
    print("\n3. Training final model...")
    metrics = model.train(X, y)
    
    print(f"   Training Metrics:")
    print(f"   Train MAE:  ₹{metrics['train_mae']:,.0f}")
    print(f"   Train RMSE: ₹{metrics['train_rmse']:,.0f}")
    print(f"   Train R²:   {metrics['train_r2']:.4f}")
    print(f"   Val MAE:    ₹{metrics['val_mae']:,.0f}")
    print(f"   Val RMSE:   ₹{metrics['val_rmse']:,.0f}")
    print(f"   Val R²:     {metrics['val_r2']:.4f}")
    
    print("\n4. Feature Importance:")
    for feat, imp in sorted(model.feature_importance.items(), key=lambda x: -x[1]):
        print(f"   {feat}: {imp:.2f}")
    
    print("\n5. Saving model...")
    model.save(output_dir)
    
    # Save encoders
    with open(output_dir / 'encoders.pkl', 'wb') as f:
        pickle.dump(encoders, f)
    
    # Plot feature importance
    plot_feature_importance(model, output_dir / 'feature_importance.png')
    
    print("\n" + "=" * 60)
    print("Training Complete!")
    print("=" * 60)
    
    return model, encoders


if __name__ == "__main__":
    main()
