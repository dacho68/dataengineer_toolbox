import os, sys

os.environ['PYSPARK_PYTHON'] = sys.executable
os.environ['PYSPARK_DRIVER_PYTHON'] = sys.executable
os.environ['HADOOP_HOME'] = r'E:\dev\DE\hadoop'

delta_cp = r'E:\dev\DE\delta-jars\delta-spark_2.12-3.3.0.jar;E:\dev\DE\delta-jars\delta-storage-3.3.0.jar'

from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .master('local[*]') \
    .config('spark.driver.extraClassPath', delta_cp) \
    .config('spark.executor.extraClassPath', delta_cp) \
    .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension') \
    .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog') \
    .config('spark.python.use.daemon', 'false') \
    .getOrCreate()

print(f"Spark version: {spark.version}")

# Test Delta class loading
try:
    spark._jvm.Class.forName("org.apache.spark.sql.delta.catalog.DeltaCatalog")
    print("Delta class: LOADED")
except Exception as e:
    print(f"Delta class: FAILED - {e}")

# Test DataFrame + Delta write
df = spark.createDataFrame([(1, "a"), (2, "b")], ["id", "val"])
df.show()

try:
    out_path = "E:/dev/DE/delta/test1"
    df.write.format("delta").mode("overwrite").save(out_path)
    print(f"Delta write: OK at {out_path}")
except Exception as e:
    print(f"Delta write: FAILED - {e}")

spark.stop()
print("DONE")
