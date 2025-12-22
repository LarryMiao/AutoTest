"""
MySQL 客户端
"""
import json
from datetime import datetime
from typing import Optional, Dict, Any

import pymysql
from loguru import logger

from autotest.core.config import MySQLConfig


class MySQLClient:
    """MySQL 客户端"""
    
    def __init__(self, config: MySQLConfig):
        self.config = config
        self.conn: Optional[pymysql.Connection] = None
        
        if config.enable:
            self._connect()
            self._init_tables()
    
    def _connect(self):
        """连接到 MySQL"""
        try:
            self.conn = pymysql.connect(
                host=self.config.host,
                port=self.config.port,
                user=self.config.user,
                password=self.config.password,
                database=self.config.db,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            logger.info(f"Connected to MySQL at {self.config.host}:{self.config.port}")
        except Exception as e:
            logger.error(f"Failed to connect to MySQL: {e}")
            self.conn = None
    
    def _init_tables(self):
        """初始化数据库表"""
        if not self.conn:
            return
        
        try:
            with self.conn.cursor() as cursor:
                # test_plan 表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS test_plan (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        name VARCHAR(255) NOT NULL,
                        robot_id VARCHAR(50) NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        config_json TEXT,
                        INDEX idx_robot_id (robot_id),
                        INDEX idx_created_at (created_at)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """)
                
                # test_run 表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS test_run (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        plan_id INT,
                        start_ts DATETIME NOT NULL,
                        end_ts DATETIME,
                        status VARCHAR(50),
                        pass_rate DECIMAL(5, 2),
                        allure_path VARCHAR(500),
                        INDEX idx_plan_id (plan_id),
                        INDEX idx_start_ts (start_ts),
                        FOREIGN KEY (plan_id) REFERENCES test_plan(id) ON DELETE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """)
                
                # test_case 表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS test_case (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        run_id INT NOT NULL,
                        suite VARCHAR(255),
                        name VARCHAR(255) NOT NULL,
                        status VARCHAR(50),
                        duration_ms INT,
                        error_summary TEXT,
                        INDEX idx_run_id (run_id),
                        INDEX idx_status (status),
                        FOREIGN KEY (run_id) REFERENCES test_run(id) ON DELETE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """)
            
            self.conn.commit()
            logger.info("MySQL tables initialized")
        except Exception as e:
            logger.error(f"Failed to initialize MySQL tables: {e}")
    
    def create_plan(self, name: str, robot_id: str, config: Dict[str, Any]) -> Optional[int]:
        """创建测试计划"""
        if not self.conn:
            return None
        
        try:
            with self.conn.cursor() as cursor:
                sql = """
                    INSERT INTO test_plan (name, robot_id, config_json)
                    VALUES (%s, %s, %s)
                """
                cursor.execute(sql, (name, robot_id, json.dumps(config, ensure_ascii=False)))
                self.conn.commit()
                logger.info(f"Created test plan: {name} (ID: {cursor.lastrowid})")
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Failed to create test plan: {e}")
            return None
    
    def create_run(self, plan_id: int) -> Optional[int]:
        """创建测试运行"""
        if not self.conn:
            return None
        
        try:
            with self.conn.cursor() as cursor:
                sql = """
                    INSERT INTO test_run (plan_id, start_ts, status)
                    VALUES (%s, %s, 'running')
                """
                cursor.execute(sql, (plan_id, datetime.now()))
                self.conn.commit()
                logger.info(f"Created test run (ID: {cursor.lastrowid})")
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Failed to create test run: {e}")
            return None
    
    def update_run(self, run_id: int, status: str, pass_rate: float, allure_path: str = ""):
        """更新测试运行"""
        if not self.conn:
            return
        
        try:
            with self.conn.cursor() as cursor:
                sql = """
                    UPDATE test_run
                    SET end_ts = %s, status = %s, pass_rate = %s, allure_path = %s
                    WHERE id = %s
                """
                cursor.execute(sql, (datetime.now(), status, pass_rate, allure_path, run_id))
                self.conn.commit()
                logger.info(f"Updated test run {run_id}: {status}, pass_rate={pass_rate:.2f}%")
        except Exception as e:
            logger.error(f"Failed to update test run: {e}")
    
    def create_case(self, run_id: int, suite: str, name: str, status: str,
                    duration_ms: int, error_summary: str = ""):
        """创建测试用例记录"""
        if not self.conn:
            return
        
        try:
            with self.conn.cursor() as cursor:
                sql = """
                    INSERT INTO test_case (run_id, suite, name, status, duration_ms, error_summary)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                cursor.execute(sql, (run_id, suite, name, status, duration_ms, error_summary))
                self.conn.commit()
                logger.debug(f"Created test case record: {suite}::{name} - {status}")
        except Exception as e:
            logger.error(f"Failed to create test case: {e}")
    
    def close(self):
        """关闭连接"""
        if self.conn:
            self.conn.close()
            logger.info("Closed MySQL connection")

