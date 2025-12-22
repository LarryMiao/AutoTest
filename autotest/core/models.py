"""
数据模型（基于 /state 接口响应）
"""
from typing import List, Optional
from pydantic import BaseModel, Field


class BMSInfo(BaseModel):
    """电池管理系统信息"""
    alarm: Optional[int] = None
    cell_num: Optional[int] = None
    cur_cadc: Optional[int] = None
    cycle_count: Optional[int] = None
    fcc: Optional[float] = None
    hsoc: Optional[int] = None
    pack_status: Optional[int] = None
    protect: Optional[int] = None
    rc: Optional[float] = None
    rsoc: Optional[int] = None
    run_time: Optional[int] = None
    soc: Optional[int] = None
    temp: Optional[List[float]] = Field(default_factory=list)
    tmax: Optional[float] = None
    tmin: Optional[float] = None
    vcell: Optional[List[float]] = Field(default_factory=list)
    vmax: Optional[int] = None
    vmaxmin_no: Optional[int] = None
    vmin: Optional[int] = None
    voltage: Optional[float] = None
    # 旧字段保留兼容性
    current: Optional[float] = None
    soh: Optional[int] = None
    temperature: Optional[List[float]] = Field(default_factory=list)
    max_temp: Optional[float] = None
    min_temp: Optional[float] = None
    max_vcell: Optional[int] = None
    min_vcell: Optional[int] = None


class CarInfo(BaseModel):
    """小车基本信息"""
    action_doing: Optional[bool] = None
    action_type: Optional[int] = None
    charger_comm_status: Optional[bool] = None
    charger_status: Optional[bool] = None
    driving: Optional[bool] = None
    error_code: Optional[List[int]] = Field(default_factory=list)
    error_level: Optional[int] = None
    error_status: Optional[bool] = None
    error_version: Optional[str] = None
    estop: Optional[bool] = None
    estop_resource: Optional[int] = None
    fatal: Optional[bool] = None
    initialization: Optional[int] = None
    is_localized: Optional[bool] = None
    load: Optional[bool] = None
    led_version: Optional[str] = None
    main_version: Optional[str] = None
    map_version: Optional[str] = None
    mapmode: Optional[bool] = None
    mode: Optional[int] = None  # 0=手动, 1=半自动, 2=联机
    obs1_version: Optional[str] = None
    obs2_version: Optional[str] = None
    on_tag: Optional[bool] = None
    on_track: Optional[bool] = None
    param_version: Optional[str] = None
    releasing: Optional[bool] = None
    self_check: Optional[int] = None
    slave_version: Optional[str] = None
    sleeping: Optional[bool] = None
    soc: Optional[int] = None
    task_id: Optional[int] = None
    task_state: Optional[int] = None
    warning: Optional[bool] = None
    # 旧字段保留兼容性
    lift_state: Optional[int] = None
    charge_state: Optional[int] = None
    mother_track: Optional[bool] = None
    son_track: Optional[bool] = None


class HallInfo(BaseModel):
    """霍尔传感器信息"""
    hallValue: Optional[List[float]] = Field(default_factory=list)
    hall_bias: Optional[List[float]] = Field(default_factory=list)
    hall_ok: Optional[bool] = None
    hall_strength: Optional[float] = None
    hall_version: Optional[str] = None
    m_hall_value: Optional[float] = None
    s_hall_value: Optional[float] = None
    uid: Optional[str] = None
    uid_ok: Optional[bool] = None
    # 旧字段保留兼容性
    version: Optional[str] = None


class Location(BaseModel):
    """位置信息"""
    corretvaluex: Optional[float] = None
    corretvaluey: Optional[float] = None
    lift_horseshoe_en: Optional[bool] = None
    storage_x: Optional[int] = None
    storage_y: Optional[int] = None
    x: Optional[float] = None
    y: Optional[float] = None
    z: Optional[float] = None
    # 旧字段保留兼容性
    theta: Optional[float] = None
    storage_z: Optional[int] = None


class MotorInfo(BaseModel):
    """电机信息"""
    current: Optional[int] = None
    driver_error: Optional[int] = None
    driver_init_status: Optional[int] = None
    enable: Optional[bool] = None
    encoder: Optional[int] = None
    jerk: Optional[bool] = None
    mode: Optional[int] = None
    position: Optional[float] = None
    pulse_velocity: Optional[int] = None
    status: Optional[int] = None
    velocity: Optional[float] = None
    # 旧字段保留兼容性
    error: Optional[int] = None
    temperature: Optional[float] = None


class ObsInfo(BaseModel):
    """避障信息"""
    mom1: Optional[float] = None
    mom1_strength: Optional[int] = None
    mom2: Optional[float] = None
    mom2_strength: Optional[int] = None
    scout1: Optional[float] = None
    scout1_strength: Optional[int] = None
    scout2: Optional[float] = None
    scout2_strength: Optional[int] = None
    sensor_type: Optional[int] = None
    son1: Optional[float] = None
    son1_strength: Optional[int] = None
    son2: Optional[float] = None
    son2_strength: Optional[int] = None
    track1: Optional[float] = None
    track1_strength: Optional[int] = None
    track2: Optional[float] = None
    track2_strength: Optional[int] = None
    # 旧字段保留兼容性
    mom_forward: Optional[int] = None
    mom_backward: Optional[int] = None
    son_forward: Optional[int] = None
    son_backward: Optional[int] = None
    scout_forward: Optional[int] = None
    scout_backward: Optional[int] = None
    track_left: Optional[int] = None
    track_right: Optional[int] = None
    mom_forward_strength: Optional[int] = None
    mom_backward_strength: Optional[int] = None
    son_forward_strength: Optional[int] = None
    son_backward_strength: Optional[int] = None
    scout_forward_strength: Optional[int] = None
    scout_backward_strength: Optional[int] = None
    track_left_strength: Optional[int] = None
    track_right_strength: Optional[int] = None
    obs_version: Optional[str] = None
    version: Optional[str] = None  # 旧字段保留兼容性


class TOFInfo(BaseModel):
    """TOF 传感器信息"""
    calcu1_state: Optional[bool] = None
    calcu2_state: Optional[bool] = None
    delta1_dis: Optional[float] = None
    delta2_dis: Optional[float] = None
    tray_angle: Optional[float] = None
    tray_drift: Optional[float] = None
    tray_error: Optional[int] = None
    tray_exist: Optional[bool] = None
    tray_parse_status: Optional[bool] = None
    tray_sensor1: Optional[List[int]] = Field(default_factory=list)
    tray_sensor2: Optional[List[int]] = Field(default_factory=list)
    tray_version: Optional[str] = None
    # 旧字段保留兼容性
    tray_1: Optional[int] = None
    tray_2: Optional[int] = None
    tray_3: Optional[int] = None
    tray_4: Optional[int] = None
    sensor: Optional[List[int]] = Field(default_factory=list)
    version: Optional[str] = None
    temperature: Optional[float] = None


class RobotState(BaseModel):
    """机器人完整状态"""
    bmsinfo: Optional[BMSInfo] = None
    carinfo: Optional[CarInfo] = None
    hallinfo: Optional[HallInfo] = None
    location: Optional[Location] = None
    motor_lift: Optional[MotorInfo] = None
    motor_mother: Optional[MotorInfo] = None
    motor_son: Optional[MotorInfo] = None
    obsinfo: Optional[ObsInfo] = None
    tofinfo: Optional[TOFInfo] = None
    timestamp: Optional[int] = None


class ControlRequest(BaseModel):
    """控制请求"""
    cmdtype: int
    x: Optional[float] = None
    y: Optional[float] = None
    z: Optional[float] = None


class ControlResponse(BaseModel):
    """控制响应 - 支持多种响应格式"""
    # 新格式：{'ok': True/False}
    ok: Optional[bool] = None
    # 旧格式：{'code': 0, 'message': 'xxx'}
    code: Optional[int] = None
    message: Optional[str] = None
    data: Optional[dict] = None
    
    def __init__(self, **data):
        """初始化，自动适配不同格式"""
        # 如果是 {'ok': True} 格式，转换为 code/message 格式
        if 'ok' in data and 'code' not in data:
            data['code'] = 0 if data['ok'] else -1
            data['message'] = 'Success' if data['ok'] else 'Failed'
        # 如果只有 code/message，确保它们不为 None
        elif 'code' in data and 'ok' not in data:
            data['ok'] = (data.get('code', -1) == 0)
        super().__init__(**data)


