from flask import Flask, render_template, jsonify, request, session, redirect, url_for, send_file
# Import analytics logic from our new module
import analytics
import io
import pandas as pd

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Replace with a real secret key in production

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/sales')
def sales():
    return render_template('sales.html')

@app.route('/landing')
def landing():
    return render_template('antigravity-landing.html')

@app.route('/api/historical')
def get_historical_data():
    try:
        # Load and process data using analytics module
        df = analytics.load_sales_data()
        monthly_data = analytics.preprocess_data(df)
        
        # Convert to list of dicts for JSON response
        data = monthly_data.to_dict(orient='records')
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/forecast')
def get_forecast():
    try:
        df = analytics.load_sales_data()
        monthly_data = analytics.preprocess_data(df)
        model = analytics.train_forecast_model(monthly_data)
        forecast_df = analytics.forecast_revenue(model, monthly_data)
        
        data = forecast_df.to_dict(orient='records')
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sensitivity')
def get_sensitivity():
    try:
        # Get parameters from query string, default to 0 if not provided
        conversion_increase = float(request.args.get('conversion', 0)) / 100
        deal_size_increase = float(request.args.get('deal_size', 0)) / 100
        
        df = analytics.load_sales_data()
        monthly_data = analytics.preprocess_data(df)
        model = analytics.train_forecast_model(monthly_data)
        forecast_df = analytics.forecast_revenue(model, monthly_data)
        
        base_revenue = forecast_df["Expected Revenue"].iloc[0]
        adjusted_revenue = analytics.sensitivity_analysis(
            base_revenue, conversion_increase, deal_size_increase
        )
        
        return jsonify({
            'base_revenue': base_revenue,
            'adjusted_revenue': adjusted_revenue,
            'difference': adjusted_revenue - base_revenue
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis')
def get_kpis():
    try:
        df = analytics.load_sales_data()
        kpis = analytics.get_dashboard_kpis(df)
        return jsonify(kpis)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/add_sales', methods=['POST'])
def add_sales():
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        required_fields = ['order_date', 'country', 'state', 'product_category', 'sales_amount']
        missing = [f for f in required_fields if not data.get(f)]
        if missing:
             return jsonify({'error': f'Missing fields: {", ".join(missing)}'}), 400

        try:
            sales_amount = float(data.get('sales_amount'))
        except ValueError:
            return jsonify({'error': 'Invalid sales amount'}), 400

        success = analytics.add_sales_record(
            order_date=data.get('order_date'),
            country=data.get('country'),
            state=data.get('state'),
            product_category=data.get('product_category'),
            sales_amount=sales_amount,
            quantity=data.get('quantity', 1),
            lead_source=data.get('lead_source', 'Website')
        )
        
        if success:
            return jsonify({'message': 'Sales record added successfully'})
        else:
            return jsonify({'error': 'Failed to add record'}), 500
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/delete_sales/<int:order_id>', methods=['DELETE'])
def delete_sales(order_id):
    """Delete a sales record by order_id."""
    if analytics.delete_sales_record(order_id):
        return jsonify({'message': f'Record {order_id} deleted successfully'})
    else:
        return jsonify({'error': 'Record not found or database error'}), 404

@app.route('/api/reset', methods=['POST'])
def reset_data():
    """Reset all data - clear the sales_data table."""
    if analytics.reset_all_data():
        return jsonify({'message': 'All data has been reset. Database cleared.'})
    else:
        return jsonify({'error': 'Failed to reset database'}), 500

@app.route('/insights')
def insights():
    return render_template('insights.html')

@app.route('/api/insights_data')
def get_insights_data():
    try:
        df = analytics.load_sales_data()
        df['order_date'] = pd.to_datetime(df['order_date'])
        
        # Use the latest year in data as current year for demo purposes
        current_year = df['order_date'].dt.year.max()
        
        # Physical Data (Recent 50 sales records)
        recent_data = df.sort_values(by='order_date', ascending=False).head(50)
        physical_data = recent_data[['order_date', 'product_category', 'sales_amount']].copy()
        physical_data['order_date'] = physical_data['order_date'].dt.strftime('%Y-%m-%d')
        physical_data = physical_data.rename(columns={'order_date': 'Date', 'product_category': 'Category', 'sales_amount': 'Amount'})
        
        # Revenue Mix for current calendar year grouped by product_category
        current_year_data = df[df['order_date'].dt.year == current_year]
        revenue_mix = current_year_data.groupby('product_category')['sales_amount'].sum().reset_index()
        revenue_mix = revenue_mix.rename(columns={'product_category': 'category', 'sales_amount': 'revenue'})
        
        return jsonify({
            'physical_data': physical_data.to_dict(orient='records'),
            'revenue_mix': revenue_mix.to_dict(orient='records')
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
