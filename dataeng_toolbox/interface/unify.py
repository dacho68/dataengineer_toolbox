################################################
## Design Pattern: The Backend Adapter Pattern
################################################

##################
## BaseDataFrame
#################
class BaseDataFrame:
    def select(self, *cols):
        raise NotImplementedError

    def filter(self, expr):
        raise NotImplementedError

    def group_by(self, *cols):
        raise NotImplementedError

    def join(self, other, on, how="inner"):
        raise NotImplementedError

    def to_pandas(self):
        raise NotImplementedError

    def create_view(self, name):
        raise NotImplementedError

    def write_parquet(self, path):
        raise NotImplementedError

    @property
    def schema(self):
        raise NotImplementedError

    def explain(self):
        raise NotImplementedError

    def cache(self):
        raise NotImplementedError

    def repartition(self, num_partitions):
        raise NotImplementedError

    def limit(self, n):
        raise NotImplementedError

##################
##
##################
class BaseTable:
    def merge(self, source, on, when_matched=None, when_not_matched=None):
        raise NotImplementedError

    def delete_when_matched(self, source, on, when_matched=None):
        raise NotImplementedError

    def delete_when_not_matched(self, source, on, when_not_matched=None):
        raise NotImplementedError

    def scd2(self, source, key_cols, compare_cols, effective_col="effective_date", end_col="end_date", current_col="is_current"):
        raise NotImplementedError

    def scd1(self, source, key_cols, update_cols):
        raise NotImplementedError
##################
##
##################

class SparkTable(BaseTable):
    def __init__(self, spark, table_name):
        self.spark = spark
        self.table_name = table_name

    def merge(self, source, on, when_matched=None, when_not_matched=None):
        from delta.tables import DeltaTable

        delta_table = DeltaTable.forName(self.spark, self.table_name)
        src_df = source.df  # SparkDataFrameAdapter

        builder = delta_table.alias("t").merge(
            src_df.alias("s"),
            on  # e.g. "t.id = s.id"
        )

        if when_matched:
            builder = when_matched(builder)  # user-supplied function

        if when_not_matched:
            builder = when_not_matched(builder)

        builder.execute()

    def delete_when_matched(self, source, on, when_matched=None):
        from delta.tables import DeltaTable

        delta_table = DeltaTable.forName(self.spark, self.table_name)
        src_df = source.df  # SparkDataFrameAdapter

        builder = delta_table.alias("t").merge(src_df.alias("s"), on)
        builder = builder.whenMatchedDelete(condition=when_matched) if when_matched else builder.whenMatchedDelete()
        builder.execute()

    def delete_when_not_matched(self, source, on, when_not_matched=None):
        from delta.tables import DeltaTable

        delta_table = DeltaTable.forName(self.spark, self.table_name)
        src_df = source.df  # SparkDataFrameAdapter

        # "not matched" here means target rows with no match in source.
        builder = delta_table.alias("t").merge(src_df.alias("s"), on)
        builder = (
            builder.whenNotMatchedBySourceDelete(condition=when_not_matched)
            if when_not_matched
            else builder.whenNotMatchedBySourceDelete()
        )
        builder.execute()

    def scd2(self, source, key_cols, compare_cols, effective_col="effective_date", end_col="end_date", current_col="is_current"):
        from delta.tables import DeltaTable
        from pyspark.sql import functions as F

        delta_table = DeltaTable.forName(self.spark, self.table_name)
        target_df = delta_table.toDF()
        src_df = source.df  # SparkDataFrameAdapter

        change_cond = " OR ".join(f"t.{c} <> s.{c}" for c in compare_cols)
        matched_and_changed = f"t.{current_col} = true AND ({change_cond})"
        merge_key = F.concat_ws("||", *[F.col(c).cast("string") for c in key_cols])

        # Closed current rows need a brand-new version; a null merge key forces them to be INSERTed.
        to_insert = (
            target_df.alias("t")
            .join(src_df.alias("s"), key_cols)
            .where(matched_and_changed)
            .select("s.*")
        )

        staged = src_df.withColumn("_merge_key", merge_key).unionByName(
            to_insert.withColumn("_merge_key", F.lit(None)), allowMissingColumns=True
        )

        on_expr = "concat_ws('||', " + ", ".join(f"t.{c}" for c in key_cols) + ") = s._merge_key"

        (
            delta_table.alias("t")
            .merge(staged.alias("s"), on_expr)
            .whenMatchedUpdate(
                condition=matched_and_changed,
                set={current_col: "false", end_col: "current_date()"},
            )
            .whenNotMatchedInsert(
                values={
                    **{c: f"s.{c}" for c in src_df.columns},
                    effective_col: "current_date()",
                    end_col: "null",
                    current_col: "true",
                }
            )
            .execute()
        )

    def scd1(self, source, key_cols, update_cols):
        from delta.tables import DeltaTable

        delta_table = DeltaTable.forName(self.spark, self.table_name)
        src_df = source.df  # SparkDataFrameAdapter

        on_expr = " AND ".join(f"t.{c} = s.{c}" for c in key_cols)

        (
            delta_table.alias("t")
            .merge(src_df.alias("s"), on_expr)
            .whenMatchedUpdate(set={c: f"s.{c}" for c in update_cols})
            .whenNotMatchedInsertAll()
            .execute()
        )

##################
##
##################
class DuckDBTable(BaseTable):
    def __init__(self, con, table_name):
        self.con = con
        self.table_name = table_name

    def merge(self, source, on, when_matched=None, when_not_matched=None):
        # source is DuckDBDataFrameAdapter
        self.con.register("source_tmp", source.rel)

        # You can generate SQL from callbacks or templates
        sql = f"""
        MERGE INTO {self.table_name} AS t
        USING source_tmp AS s
        ON {on}
        WHEN MATCHED THEN
            {when_matched or "UPDATE SET * = s.*"}
        WHEN NOT MATCHED THEN
            {when_not_matched or "INSERT VALUES (s.*)"}
        """
        self.con.execute(sql)

    def delete_when_matched(self, source, on, when_matched=None):
        # source is DuckDBDataFrameAdapter
        self.con.register("source_tmp", source.rel)

        condition = f" AND {when_matched}" if when_matched else ""
        sql = f"""
        DELETE FROM {self.table_name} AS t
        USING source_tmp AS s
        WHERE {on}{condition}
        """
        self.con.execute(sql)

    def delete_when_not_matched(self, source, on, when_not_matched=None):
        # source is DuckDBDataFrameAdapter; deletes target rows with no match in source.
        self.con.register("source_tmp", source.rel)

        condition = f" AND {when_not_matched}" if when_not_matched else ""
        sql = f"""
        DELETE FROM {self.table_name} AS t
        WHERE NOT EXISTS (
            SELECT 1 FROM source_tmp AS s WHERE {on}
        ){condition}
        """
        self.con.execute(sql)

    def scd2(self, source, key_cols, compare_cols, effective_col="effective_date", end_col="end_date", current_col="is_current"):
        # source is DuckDBDataFrameAdapter
        self.con.register("source_tmp", source.rel)

        key_join = " AND ".join(f"t.{c} = s.{c}" for c in key_cols)
        change_cond = " OR ".join(f"t.{c} <> s.{c}" for c in compare_cols)

        # 1. Close out current rows whose tracked columns changed.
        self.con.execute(f"""
        UPDATE {self.table_name} AS t
        SET {end_col} = current_date, {current_col} = false
        FROM source_tmp AS s
        WHERE {key_join} AND t.{current_col} = true AND ({change_cond})
        """)

        # 2. Insert a fresh current row for brand-new keys and for keys just closed above.
        key_null_check = " AND ".join(f"t.{c} IS NULL" for c in key_cols)
        self.con.execute(f"""
        INSERT INTO {self.table_name}
        SELECT s.*, current_date AS {effective_col}, NULL AS {end_col}, true AS {current_col}
        FROM source_tmp AS s
        LEFT JOIN (SELECT * FROM {self.table_name} WHERE {current_col} = true) AS t
        ON {key_join}
        WHERE {key_null_check}
        """)

    def scd1(self, source, key_cols, update_cols):
        # source is DuckDBDataFrameAdapter
        self.con.register("source_tmp", source.rel)

        on_expr = " AND ".join(f"t.{c} = s.{c}" for c in key_cols)
        set_clause = ", ".join(f"{c} = s.{c}" for c in update_cols)

        sql = f"""
        MERGE INTO {self.table_name} AS t
        USING source_tmp AS s
        ON {on_expr}
        WHEN MATCHED THEN
            UPDATE SET {set_clause}
        WHEN NOT MATCHED THEN
            INSERT VALUES (s.*)
        """
        self.con.execute(sql)

##################
##
##################
class SparkDataFrameAdapter(BaseDataFrame):
    def __init__(self, spark_df):
        self.df = spark_df


    def select(self, *cols):
        return SparkDataFrameAdapter(self.df.select(*cols))

    def filter(self, expr):
        return SparkDataFrameAdapter(self.df.filter(expr))

    def group_by(self, *cols):
        return SparkDataFrameAdapter(self.df.groupBy(*cols))

    def join(self, other, on, how="inner"):
        return SparkDataFrameAdapter(self.df.join(other.df, on, how))

    def to_pandas(self):
        return self.df.toPandas()

    def create_view(self, name):
        self.df.createOrReplaceTempView(name)

    def write_parquet(self, path):
        self.df.write.parquet(path)

    @property
    def schema(self):
        return self.df.schema

    def explain(self):
        self.df.explain()

    def cache(self):
        return SparkDataFrameAdapter(self.df.cache())

    def repartition(self, num_partitions):
        return SparkDataFrameAdapter(self.df.repartition(num_partitions))

    def limit(self, n):
        return SparkDataFrameAdapter(self.df.limit(n))

##################
##
##################
class DuckDBDataFrameAdapter(BaseDataFrame):
    def __init__(self, relation, con):
        self.rel = relation
        self.con = con

    def select(self, *cols):
        return DuckDBDataFrameAdapter(self.rel.project(", ".join(cols)), self.con)

    def filter(self, expr):
        return DuckDBDataFrameAdapter(self.rel.filter(expr), self.con)

    def group_by(self, *cols):
        return DuckDBDataFrameAdapter(self.rel.aggregate_group(", ".join(cols)), self.con)

    def join(self, other, on, how="inner"):
        return DuckDBDataFrameAdapter(self.rel.join(other.rel, on=on, how=how), self.con)

    def to_pandas(self):
        return self.rel.df()

    def create_view(self, name):
        self.rel.create_view(name)

    def write_parquet(self, path):
        self.rel.write_parquet(path)

    @property
    def schema(self):
        return list(zip(self.rel.columns, self.rel.types))

    def explain(self):
        print(self.rel.explain())

    def cache(self):
        # DuckDB relations are lazy; materialize the query result to "cache" it.
        materialized = self.con.sql(f"SELECT * FROM ({self.rel.sql_query()})")
        return DuckDBDataFrameAdapter(materialized, self.con)

    def repartition(self, num_partitions):
        # DuckDB is single-node and has no partition concept; return unchanged.
        return DuckDBDataFrameAdapter(self.rel, self.con)

    def limit(self, n):
        return DuckDBDataFrameAdapter(self.rel.limit(n), self.con)
    
##################
##
##################
class UnifiedSession:
    def __init__(self, engine="duckdb", spark=None, duckdb_con=None):
        self.engine = engine
        self.spark = spark
        self.con = duckdb_con

    def table(self, name):
        if self.engine == "spark":
            return SparkTable(self.spark, name)
        if self.engine == "duckdb":
            return DuckDBTable(self.con, name)

    def read_parquet(self, path):
        if self.engine == "spark":
            df = self.spark.read.parquet(path)
            return SparkDataFrameAdapter(df)

        if self.engine == "duckdb":
            rel = self.con.read_parquet(path)
            return DuckDBDataFrameAdapter(rel, self.con)

    def read_csv(self, path):
        if self.engine == "spark":
            df = self.spark.read.csv(path, header=True, inferSchema=True)
            return SparkDataFrameAdapter(df)

        if self.engine == "duckdb":
            rel = self.con.read_csv(path)
            return DuckDBDataFrameAdapter(rel, self.con)

    def write_parquet(self, data_frame, path):
        data_frame.write_parquet(path)

    def write_table(self, data_frame, table_name, mode="overwrite"):
        if self.engine == "spark":
            data_frame.df.write.format("delta").mode(mode).saveAsTable(table_name)
            return

        if self.engine == "duckdb":
            self.con.register("__write_tmp", data_frame.rel)

            if mode == "overwrite":
                self.con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM __write_tmp")
            elif mode == "append":
                exists = self.con.execute(
                    "SELECT 1 FROM information_schema.tables WHERE table_name = ?", [table_name]
                ).fetchone()
                if exists:
                    self.con.execute(f"INSERT INTO {table_name} SELECT * FROM __write_tmp")
                else:
                    self.con.execute(f"CREATE TABLE {table_name} AS SELECT * FROM __write_tmp")
            else:
                raise ValueError(f"Unsupported write mode: {mode}")
            return

    def sql(self, query):
        if self.engine == "spark":
            df = self.spark.sql(query)
            return SparkDataFrameAdapter(df)

        if self.engine == "duckdb":
            rel = self.con.sql(query)
            return DuckDBDataFrameAdapter(rel, self.con)


def example_spark_usage():
    # Example usage of UnifiedSession
    spark = ...  # Initialize SparkSession
    duckdb_con = ...  # Initialize DuckDB connection

    unified_session = UnifiedSession(engine="spark", spark=spark)
    df1 = unified_session.read_parquet("path/to/parquet1")
    df2 = unified_session.read_parquet("path/to/parquet2")

    result_df = df1.join(df2, on="id").filter("value > 100").select("id", "value")
    result_df.create_view("result_view")

    pandas_df = result_df.to_pandas()


def example_duckdb_usage():
    # Example usage of UnifiedSession
    spark = ...  # Initialize SparkSession
    duckdb_con = ...  # Initialize DuckDB connection

    unified_session = UnifiedSession(engine="duckdb", duckdb_con=duckdb_con)
    df1 = unified_session.read_parquet("path/to/parquet1")
    df2 = unified_session.read_parquet("path/to/parquet2")

    result_df = df1.join(df2, on="id").filter("value > 100").select("id", "value")
    result_df.create_view("result_view")

    pandas_df = result_df.to_pandas()