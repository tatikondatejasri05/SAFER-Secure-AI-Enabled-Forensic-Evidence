#!/usr/bin/env bash
# ============================================================
# SAFER - Run All Experiments
# ============================================================
# This script runs every experiment module in the correct order,
# capturing results and timing information.
#
# Usage:
#     chmod +x scripts/run_experiments.sh
#     ./scripts/run_experiments.sh
#
# Prerequisites:
#     - Python 3.11+ with all dependencies installed
#     - PostgreSQL running with seeded data
#     - MinIO running with evidence bucket created
# ============================================================

set -euo pipefail

# ── Configuration ───────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
RESULTS_DIR="$PROJECT_ROOT/data/experiment_results"
LOG_FILE="$RESULTS_DIR/experiment_run_$(date +%Y%m%d_%H%M%S).log"
PYTHON="${PYTHON:-python3}"

# ── Colors ──────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ── Helper Functions ────────────────────────────────────────

print_header() {
    echo ""
    echo -e "${BLUE}============================================================${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}============================================================${NC}"
    echo ""
}

print_step() {
    echo -e "${CYAN}[$(date '+%H:%M:%S')]${NC} ${GREEN}▶${NC} $1"
}

print_warning() {
    echo -e "${CYAN}[$(date '+%H:%M:%S')]${NC} ${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${CYAN}[$(date '+%H:%M:%S')]${NC} ${RED}✗${NC} $1"
}

print_success() {
    echo -e "${CYAN}[$(date '+%H:%M:%S')]${NC} ${GREEN}✓${NC} $1"
}

run_experiment() {
    local name="$1"
    local script="$2"
    local start_time end_time duration

    print_step "Running: $name"
    start_time=$(date +%s)

    if $PYTHON "$script" 2>&1 | tee -a "$LOG_FILE"; then
        end_time=$(date +%s)
        duration=$((end_time - start_time))
        print_success "$name completed in ${duration}s"
        echo "$name,success,$duration" >> "$RESULTS_DIR/summary.csv"
        return 0
    else
        end_time=$(date +%s)
        duration=$((end_time - start_time))
        print_error "$name FAILED after ${duration}s"
        echo "$name,failed,$duration" >> "$RESULTS_DIR/summary.csv"
        return 1
    fi
}

# ── Pre-flight Checks ──────────────────────────────────────

print_header "SAFER – Experiment Runner"

echo -e "Project Root : ${CYAN}$PROJECT_ROOT${NC}"
echo -e "Python       : ${CYAN}$($PYTHON --version 2>&1)${NC}"
echo -e "Timestamp    : ${CYAN}$(date '+%Y-%m-%d %H:%M:%S %Z')${NC}"
echo ""

# Create results directory
mkdir -p "$RESULTS_DIR"

# Initialize CSV summary
echo "experiment,status,duration_seconds" > "$RESULTS_DIR/summary.csv"

# Start logging
echo "SAFER Experiment Run - $(date)" > "$LOG_FILE"
echo "==========================================" >> "$LOG_FILE"

# ── Experiment Sequence ─────────────────────────────────────

TOTAL_START=$(date +%s)
PASS=0
FAIL=0

# Experiment 1: Hash Verification & Integrity
print_header "Experiment 1 / 6 – Hash Verification & Evidence Integrity"
if run_experiment \
    "Hash Verification" \
    "$PROJECT_ROOT/backend/ml/hash_verification.py"; then
    ((PASS++))
else
    ((FAIL++))
fi

# Experiment 2: AI Evidence Classification
print_header "Experiment 2 / 6 – AI-Powered Evidence Classification"
if run_experiment \
    "Evidence Classification" \
    "$PROJECT_ROOT/backend/ml/evidence_classifier.py"; then
    ((PASS++))
else
    ((FAIL++))
fi

# Experiment 3: Anomaly Detection
print_header "Experiment 3 / 6 – Anomaly Detection in Access Patterns"
if run_experiment \
    "Anomaly Detection" \
    "$PROJECT_ROOT/backend/ml/anomaly_detector.py"; then
    ((PASS++))
else
    ((FAIL++))
fi

# Experiment 4: FAISS Similarity Search
print_header "Experiment 4 / 6 – FAISS Similarity Search"
if run_experiment \
    "Similarity Search" \
    "$PROJECT_ROOT/backend/ml/similarity_search.py"; then
    ((PASS++))
else
    ((FAIL++))
fi

# Experiment 5: NLP Analysis
print_header "Experiment 5 / 6 – NLP-Powered Evidence Analysis"
if run_experiment \
    "NLP Analysis" \
    "$PROJECT_ROOT/backend/ml/nlp_analyzer.py"; then
    ((PASS++))
else
    ((FAIL++))
fi

# Experiment 6: Timeline Analysis
print_header "Experiment 6 / 6 – Automated Timeline Reconstruction"
if run_experiment \
    "Timeline Analysis" \
    "$PROJECT_ROOT/backend/ml/timeline_analyzer.py"; then
    ((PASS++))
else
    ((FAIL++))
fi

# ── Summary ─────────────────────────────────────────────────

TOTAL_END=$(date +%s)
TOTAL_DURATION=$((TOTAL_END - TOTAL_START))
TOTAL=$((PASS + FAIL))

print_header "Experiment Run Summary"

echo -e "  Total experiments  : ${CYAN}$TOTAL${NC}"
echo -e "  Passed             : ${GREEN}$PASS${NC}"
echo -e "  Failed             : ${RED}$FAIL${NC}"
echo -e "  Total duration     : ${CYAN}${TOTAL_DURATION}s${NC}"
echo -e "  Results directory  : ${CYAN}$RESULTS_DIR${NC}"
echo -e "  Log file           : ${CYAN}$LOG_FILE${NC}"
echo -e "  Summary CSV        : ${CYAN}$RESULTS_DIR/summary.csv${NC}"
echo ""

if [ "$FAIL" -eq 0 ]; then
    print_success "All experiments completed successfully! 🎉"
    exit 0
else
    print_warning "$FAIL experiment(s) failed. Check the log for details."
    exit 1
fi
