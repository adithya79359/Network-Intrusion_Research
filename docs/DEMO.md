# Working demonstration

The demo uses synthetic data. Describe it as a functional demonstration, not CIC benchmark evidence.

1. Run `run_demo.ps1` and open http://localhost:8501.
2. Select Demo Results, Random Forest, 12 features, seed 42 and Cross-dataset test.
3. Explain the flow cards: normal/malicious counts are predictions; accuracy uses known labels.
4. Compare models and inspect the confusion matrix. Switch the training dataset to show both transfer directions.
5. Inspect Network traffic analysis, select Alerts only, and download the preview.
6. Open Analyze a CSV, upload `examples/synthetic_flows.csv`, click Analyze traffic, and inspect results. Remove its Label column to show that unlabeled traffic has no measurable accuracy.
7. Open Research & exports and download the metrics, provenance and research draft.
8. Explain that genuine research requires the original CIC2017 and CIC2018 datasets and a separate benchmark run.

Use Windows Snipping Tool screen recording or OBS for narration. The automated recording helper records the local demo browser only and produces a silent walkthrough when its optional dependencies are installed.

With the dashboard running and Google Chrome installed:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install ffmpeg
.\.venv\Scripts\python.exe scripts/record_demo.py
```

The helper verifies alert filtering, labeled and unlabeled CSV uploads, and the research tab. It saves `artifacts/demo/working_demo.webm` plus screenshots. Use `--no-video` for browser checks without recording, or `--channel msedge` for installed Microsoft Edge. On systems without either browser, install Playwright Chromium and use `--channel chromium`.
