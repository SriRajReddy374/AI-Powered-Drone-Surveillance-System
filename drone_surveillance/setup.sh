#!/bin/bash
# ═══════════════════════════════════════════════════════════════
#  setup.sh  —  One-time environment setup for Drone Surveillance
#  Run: bash setup.sh
# ═══════════════════════════════════════════════════════════════

echo ""
echo "═══════════════════════════════════════════════════════"
echo "  AI Drone Surveillance System — Environment Setup"
echo "═══════════════════════════════════════════════════════"

# 1. Create virtual environment
echo ""
echo "[1/5] Creating virtual environment..."
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 2. Upgrade pip
echo "[2/5] Upgrading pip..."
pip install --upgrade pip --quiet

# 3. Install PyTorch with CUDA (RTX 3050 → CUDA 11.8)
echo "[3/5] Installing PyTorch + CUDA 11.8..."
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118 --quiet

# 4. Install project requirements
echo "[4/5] Installing project requirements..."
pip install -r requirements.txt --quiet

# 5. Create output dirs
echo "[5/5] Creating output directories..."
mkdir -p output/reports logs models data

echo ""
echo "✅ Setup complete!"
echo ""
echo "─────────────────────────────────────────────────────"
echo "  HOW TO RUN:"
echo ""
echo "  Activate environment:"
echo "    source venv/bin/activate         (Linux/Mac)"
echo "    venv\\Scripts\\activate            (Windows)"
echo ""
echo "  Test on webcam:"
echo "    python main.py --source 0"
echo ""
echo "  Test on VisDrone video:"
echo "    python main.py --source data/uav0000013_00000_v.avi"
echo ""
echo "  Save output video:"
echo "    python main.py --source data/video.mp4 --save"
echo ""
echo "  Use heavier model (better accuracy, slower):"
echo "    python main.py --source data/video.mp4 --model yolov8m.pt"
echo ""
echo "  Start backend API:"
echo "    uvicorn backend.app:app --reload --port 8000"
echo "─────────────────────────────────────────────────────"
