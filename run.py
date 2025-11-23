from app import create_app

# Create the Flask application using the factory pattern
app = create_app()

if __name__ == "__main__":
    # Run the app in debug mode for development
    app.run(debug=True, host="127.0.0.1", port=5000)
