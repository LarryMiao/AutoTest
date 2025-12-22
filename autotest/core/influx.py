"""
InfluxDB 客户端
"""
from datetime import datetime
from typing import Dict, Any, Optional

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from loguru import logger

from autotest.core.config import InfluxDBConfig
from autotest.core.models import RobotState


class InfluxWriter:
    """InfluxDB 写入器"""
    
    def __init__(self, config: InfluxDBConfig, project: str = "rgv_autotest"):
        self.config = config
        self.project = project
        self.client: Optional[InfluxDBClient] = None
        self.write_api = None
        
        if config.enable:
            self._connect()
    
    def _connect(self):
        """连接到 InfluxDB"""
        try:
            if self.config.v1_compat:
                # v1.x 兼容模式
                from influxdb import InfluxDBClient as InfluxDBClientV1
                self.client = InfluxDBClientV1(
                    host=self.config.host,
                    port=self.config.port,
                    username=self.config.username,
                    password=self.config.password,
                    database=self.config.database
                )
                logger.info(f"Connected to InfluxDB v1.x at {self.config.host}:{self.config.port}")
            else:
                # v2.x
                self.client = InfluxDBClient(
                    url=self.config.url,
                    token=self.config.token,
                    org=self.config.org
                )
                self.write_api = self.client.write_api(write_options=SYNCHRONOUS)
                logger.info(f"Connected to InfluxDB v2.x at {self.config.url}")
        except Exception as e:
            logger.error(f"Failed to connect to InfluxDB: {e}")
            self.client = None
    
    def write_state(self, car_id: str, state: RobotState):
        """写入机器人状态"""
        if not self.client:
            return
        
        try:
            timestamp = datetime.utcnow()
            
            if self.config.v1_compat:
                # v1.x 格式
                json_body = [{
                    "measurement": "rgv_state",
                    "tags": {
                        "car_id": car_id,
                        "project": self.project
                    },
                    "time": timestamp,
                    "fields": self._extract_state_fields(state)
                }]
                self.client.write_points(json_body)
            else:
                # v2.x 格式
                point = Point("rgv_state") \
                    .tag("car_id", car_id) \
                    .tag("project", self.project) \
                    .time(timestamp, WritePrecision.NS)
                
                fields = self._extract_state_fields(state)
                for key, value in fields.items():
                    if value is not None:
                        point = point.field(key, value)
                
                self.write_api.write(bucket=self.config.bucket, record=point)
            
            logger.debug(f"Wrote state to InfluxDB for car {car_id}")
        except Exception as e:
            logger.error(f"Failed to write state to InfluxDB: {e}")
    
    def write_network(self, car_id: str, avg_rtt_ms: float, loss_pct: float):
        """写入网络质量数据"""
        if not self.client:
            return
        
        try:
            timestamp = datetime.utcnow()
            
            if self.config.v1_compat:
                json_body = [{
                    "measurement": "rgv_network",
                    "tags": {
                        "car_id": car_id,
                        "project": self.project
                    },
                    "time": timestamp,
                    "fields": {
                        "avg_rtt_ms": avg_rtt_ms,
                        "loss_pct": loss_pct
                    }
                }]
                self.client.write_points(json_body)
            else:
                point = Point("rgv_network") \
                    .tag("car_id", car_id) \
                    .tag("project", self.project) \
                    .field("avg_rtt_ms", avg_rtt_ms) \
                    .field("loss_pct", loss_pct) \
                    .time(timestamp, WritePrecision.NS)
                
                self.write_api.write(bucket=self.config.bucket, record=point)
            
            logger.debug(f"Wrote network data to InfluxDB for car {car_id}")
        except Exception as e:
            logger.error(f"Failed to write network data to InfluxDB: {e}")
    
    def write_assert(self, car_id: str, suite: str, case: str, status: str, detail: str = ""):
        """写入断言结果"""
        if not self.client:
            return
        
        try:
            timestamp = datetime.utcnow()
            
            if self.config.v1_compat:
                json_body = [{
                    "measurement": "rgv_assert",
                    "tags": {
                        "car_id": car_id,
                        "suite": suite,
                        "project": self.project
                    },
                    "time": timestamp,
                    "fields": {
                        "case": case,
                        "status": status,
                        "detail": detail
                    }
                }]
                self.client.write_points(json_body)
            else:
                point = Point("rgv_assert") \
                    .tag("car_id", car_id) \
                    .tag("suite", suite) \
                    .tag("project", self.project) \
                    .field("case", case) \
                    .field("status", status) \
                    .field("detail", detail) \
                    .time(timestamp, WritePrecision.NS)
                
                self.write_api.write(bucket=self.config.bucket, record=point)
            
            logger.debug(f"Wrote assert result to InfluxDB: {case} - {status}")
        except Exception as e:
            logger.error(f"Failed to write assert to InfluxDB: {e}")
    
    def _extract_state_fields(self, state: RobotState) -> Dict[str, Any]:
        """从状态对象提取字段"""
        fields = {}
        
        # carinfo - 完整字段
        if state.carinfo:
            bool_fields = ['action_doing', 'charger_comm_status', 'charger_status', 'driving', 
                          'error_status', 'estop', 'fatal', 'is_localized', 'load', 
                          'mapmode', 'on_tag', 'on_track', 'releasing', 'sleeping', 'warning']
            int_fields = ['action_type', 'error_level', 'estop_resource', 'initialization', 
                         'mode', 'self_check', 'soc', 'task_id', 'task_state', 'lift_state']
            str_fields = ['error_version', 'led_version', 'main_version', 'map_version', 'obs1_version', 'obs2_version', 'param_version', 'slave_version']
            
            for field in bool_fields:
                value = getattr(state.carinfo, field, None)
                if value is not None:
                    fields[f"car_{field}"] = int(value)
            
            for field in int_fields:
                value = getattr(state.carinfo, field, None)
                if value is not None:
                    fields[f"car_{field}"] = value
            
            for field in str_fields:
                value = getattr(state.carinfo, field, None)
                if value is not None:
                    fields[f"car_{field}"] = value
            
            # error_code 是列表，转为字符串
            if state.carinfo.error_code:
                fields["car_error_codes"] = ",".join(map(str, state.carinfo.error_code))
                fields["car_error_count"] = len(state.carinfo.error_code)
        
        # bmsinfo - 完整字段
        if state.bmsinfo:
            int_fields = ['alarm', 'cell_num', 'cur_cadc', 'cycle_count', 'hsoc', 
                         'pack_status', 'protect', 'rsoc', 'run_time', 'soc', 
                         'vmax', 'vmaxmin_no', 'vmin']
            float_fields = ['fcc', 'rc', 'tmax', 'tmin', 'voltage']
            
            for field in int_fields:
                value = getattr(state.bmsinfo, field, None)
                if value is not None:
                    fields[f"bms_{field}"] = value
            
            for field in float_fields:
                value = getattr(state.bmsinfo, field, None)
                if value is not None:
                    fields[f"bms_{field}"] = value
            
            # temp 和 vcell 是列表，存储最大最小平均值
            if state.bmsinfo.temp:
                valid_temps = [t for t in state.bmsinfo.temp if t > -40]
                if valid_temps:
                    fields["bms_temp_max"] = max(valid_temps)
                    fields["bms_temp_min"] = min(valid_temps)
                    fields["bms_temp_avg"] = sum(valid_temps) / len(valid_temps)
            
            if state.bmsinfo.vcell:
                fields["bms_vcell_max"] = max(state.bmsinfo.vcell)
                fields["bms_vcell_min"] = min(state.bmsinfo.vcell)
                fields["bms_vcell_avg"] = sum(state.bmsinfo.vcell) / len(state.bmsinfo.vcell)
        
        # hallinfo - 完整字段
        if state.hallinfo:
            bool_fields = ['hall_ok', 'uid_ok']
            float_fields = ['hall_strength', 'm_hall_value', 's_hall_value']
            str_fields = ['hall_version', 'uid']
            
            for field in bool_fields:
                value = getattr(state.hallinfo, field, None)
                if value is not None:
                    fields[f"hall_{field}"] = int(value)
            
            for field in float_fields:
                value = getattr(state.hallinfo, field, None)
                if value is not None:
                    fields[f"hall_{field}"] = value
            
            for field in str_fields:
                value = getattr(state.hallinfo, field, None)
                if value is not None:
                    fields[f"hall_{field}"] = value
            
            # hallValue 和 hall_bias 是列表
            if state.hallinfo.hallValue:
                fields["hall_value_avg"] = sum(state.hallinfo.hallValue) / len(state.hallinfo.hallValue)
            
            if state.hallinfo.hall_bias:
                fields["hall_bias_avg"] = sum(state.hallinfo.hall_bias) / len(state.hallinfo.hall_bias)
        
        # location - 完整字段
        if state.location:
            float_fields = ['corretvaluex', 'corretvaluey', 'x', 'y', 'z']
            int_fields = ['storage_x', 'storage_y']
            
            for field in float_fields:
                value = getattr(state.location, field, None)
                if value is not None:
                    fields[f"loc_{field}"] = value
            
            for field in int_fields:
                value = getattr(state.location, field, None)
                if value is not None:
                    fields[f"loc_{field}"] = value
        
        # motor_mother - 完整字段
        if state.motor_mother:
            int_fields = ['current', 'driver_error', 'driver_init_status', 'encoder', 
                         'mode', 'pulse_velocity', 'status']
            float_fields = ['position', 'velocity']
            bool_fields = ['enable', 'jerk']
            
            for field in int_fields:
                value = getattr(state.motor_mother, field, None)
                if value is not None:
                    fields[f"motor_mother_{field}"] = value
            
            for field in float_fields:
                value = getattr(state.motor_mother, field, None)
                if value is not None:
                    fields[f"motor_mother_{field}"] = value
            
            for field in bool_fields:
                value = getattr(state.motor_mother, field, None)
                if value is not None:
                    fields[f"motor_mother_{field}"] = int(value)
        
        # motor_son - 完整字段
        if state.motor_son:
            int_fields = ['current', 'driver_error', 'driver_init_status', 'encoder', 
                         'mode', 'pulse_velocity', 'status']
            float_fields = ['position', 'velocity']
            bool_fields = ['enable', 'jerk']
            
            for field in int_fields:
                value = getattr(state.motor_son, field, None)
                if value is not None:
                    fields[f"motor_son_{field}"] = value
            
            for field in float_fields:
                value = getattr(state.motor_son, field, None)
                if value is not None:
                    fields[f"motor_son_{field}"] = value
            
            for field in bool_fields:
                value = getattr(state.motor_son, field, None)
                if value is not None:
                    fields[f"motor_son_{field}"] = int(value)
        
        # motor_lift - 完整字段
        if state.motor_lift:
            int_fields = ['current', 'driver_error', 'driver_init_status', 'encoder', 
                         'mode', 'pulse_velocity', 'status']
            float_fields = ['position', 'velocity']
            bool_fields = ['enable', 'jerk']
            
            for field in int_fields:
                value = getattr(state.motor_lift, field, None)
                if value is not None:
                    fields[f"motor_lift_{field}"] = value
            
            for field in float_fields:
                value = getattr(state.motor_lift, field, None)
                if value is not None:
                    fields[f"motor_lift_{field}"] = value
            
            for field in bool_fields:
                value = getattr(state.motor_lift, field, None)
                if value is not None:
                    fields[f"motor_lift_{field}"] = int(value)
        
        # obsinfo - 完整字段
        if state.obsinfo:
            float_fields = ['mom1', 'mom2', 'scout1', 'scout2', 'son1', 'son2', 'track1', 'track2']
            int_fields = ['mom1_strength', 'mom2_strength', 'scout1_strength', 'scout2_strength',
                         'son1_strength', 'son2_strength', 'track1_strength', 'track2_strength', 'sensor_type']
            str_fields = ['obs_version', 'version']  # version保留兼容性
            
            for field in float_fields:
                value = getattr(state.obsinfo, field, None)
                if value is not None:
                    fields[f"obs_{field}"] = value
            
            for field in int_fields:
                value = getattr(state.obsinfo, field, None)
                if value is not None:
                    fields[f"obs_{field}"] = value
            
            for field in str_fields:
                value = getattr(state.obsinfo, field, None)
                if value is not None:
                    fields[f"obs_{field}"] = value
        
        # tofinfo - 完整字段
        if state.tofinfo:
            bool_fields = ['calcu1_state', 'calcu2_state', 'tray_exist', 'tray_parse_status']
            float_fields = ['delta1_dis', 'delta2_dis', 'tray_angle', 'tray_drift']
            int_fields = ['tray_error']
            str_fields = ['tray_version']
            
            for field in bool_fields:
                value = getattr(state.tofinfo, field, None)
                if value is not None:
                    fields[f"tof_{field}"] = int(value)
            
            for field in float_fields:
                value = getattr(state.tofinfo, field, None)
                if value is not None:
                    fields[f"tof_{field}"] = value
            
            for field in int_fields:
                value = getattr(state.tofinfo, field, None)
                if value is not None:
                    fields[f"tof_{field}"] = value
            
            for field in str_fields:
                value = getattr(state.tofinfo, field, None)
                if value is not None:
                    fields[f"tof_{field}"] = value
        
        return fields
    
    def close(self):
        """关闭连接"""
        if self.client:
            self.client.close()
            logger.info("Closed InfluxDB connection")

