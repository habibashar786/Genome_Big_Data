# PySpark local setup on Windows (Git Bash)

PySpark on Windows has a few real friction points beyond `pip install pyspark` — worth doing once, carefully, rather than debugging cryptic `winutils.exe` errors mid-Phase-7.

## 1. Java
PySpark needs a JDK (11 or 17 recommended; this project was validated against a JDK in that range). Check what you have:
```bash
java -version
```
If missing, install Temurin JDK 17 and confirm `JAVA_HOME` is set (Git Bash: `echo $JAVA_HOME`).

## 2. Hadoop winutils.exe (the classic Windows PySpark gotcha)
Spark's Hadoop libraries expect a `winutils.exe` + `hadoop.dll` even for pure local-mode runs that never touch HDFS. Without them, Spark either fails outright or silently mis-handles file permissions on writes.

```bash
mkdir -p /c/hadoop/bin
# Download winutils.exe + hadoop.dll matching your Spark's bundled Hadoop version
# (Spark 3.5.x ships with Hadoop 3.3.x) from a maintained winutils mirror, into /c/hadoop/bin
```
Then set (in `.env` is fine for reference, but these two must be real OS/session environment variables, not just `.env` — Spark's launcher reads them before Python even starts):
```bash
export HADOOP_HOME=/c/hadoop
export PATH="$HADOOP_HOME/bin:$PATH"
```
Add these two `export` lines to your shell profile (`~/.bashrc` in Git Bash) so they persist across sessions.

## 3. PYSPARK_PYTHON
Make sure PySpark's workers use the same Python as your venv, not whatever `python` resolves to globally:
```bash
export PYSPARK_PYTHON=$(which python)
```

## 4. Install
```bash
cd /c/Users/ashar/Documents/rpa_claude_desktop/Genome_Big_Data
source .venv/Scripts/activate
uv pip install -r requirements.txt   # now includes pyspark>=3.5,<4.0
```

## 5. Smoke test
```bash
python -c "from data_transformation.spark_session import get_spark_session; s = get_spark_session('smoke_test'); print(s.range(5).count()); s.stop()"
```
Expected output: `5`. A `WARN NativeCodeLoader: Unable to load native-hadoop library` warning is normal on Windows local mode and can be ignored — it's not the same as a winutils failure (which raises an actual exception on write).

## Common errors
- `java.io.IOException: Could not locate executable null\bin\winutils.exe` — `HADOOP_HOME` isn't set or `winutils.exe` isn't actually in `%HADOOP_HOME%\bin`
- Spark job hangs or silently uses 1 core — check `spark.master` is `local[*]` (see `spark_session.py`), not left as a cluster URL
- `Python in worker has different version than that in driver` — `PYSPARK_PYTHON` mismatch; set it explicitly as shown above
