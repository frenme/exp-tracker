Keeps track of machine learning experiments: parameters, metrics and artifacts for every run, with a small web interface to browse them. The server is FastAPI.

    pip install -r requirements.txt
    python run_server.py

The server listens on port 8000. mltracker is the client package, with helpers for scikit-learn, PyTorch and Jupyter. examples has a script for each of them.
