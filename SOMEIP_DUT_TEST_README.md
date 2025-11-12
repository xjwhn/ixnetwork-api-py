# SOME/IP DUT 转发测试指南

## 📋 测试场景说明

### 拓扑结构

```
┌──────────────────────────────────────────────────┐
│           IxNetwork 测试设备                      │
│                                                  │
│  ┌────────────────┐       ┌──────────────────┐  │
│  │   端口 1       │       │    端口 2        │  │
│  │  (发送端)      │       │   (接收端)       │  │
│  │                │       │                  │  │
│  │ IP: 192.168.1.10│      │ IP: 192.168.2.10 │  │
│  │ MAC: 00:11:... │       │ MAC: 00:AA:...   │  │
│  └───────┬────────┘       └────────┬─────────┘  │
└──────────┼─────────────────────────┼────────────┘
           │                         │
           │ 以太网线缆               │ 以太网线缆
           │                         │
           ▼                         ▲
    ┌──────────────────────────────────┐
    │          DUT (被测设备)           │
    │                                  │
    │  类型:                           │
    │  • 汽车以太网交换机               │
    │  • ECU 网关                      │
    │  • VLAN 交换机                   │
    │  • TSN 交换机 (802.1Qbv)         │
    │  • 防火墙/过滤器                 │
    │                                  │
    │  测试目标:                       │
    │  • 正确转发 SOME/IP 流量         │
    │  • 保持数据包完整性              │
    │  • 测量延迟和吞吐量              │
    │  • 验证 QoS/优先级               │
    └──────────────────────────────────┘
```

### 测试流程

1. **IxNetwork 端口1** 生成包含 SOME/IP 消息的 UDP 数据包
2. 数据包通过以太网发送到 **DUT**
3. **DUT** 根据配置转发/过滤数据包
4. **IxNetwork 端口2** 接收转发后的数据包
5. **IxNetwork** 统计和分析：
   - 发送帧数 vs 接收帧数（验证丢包）
   - 延迟（如果支持时间戳）
   - 吞吐量
   - 错误率

## 🔧 环境准备

### 硬件要求

- **IxNetwork 机箱**: 至少 2 个以太网端口
- **DUT 设备**: 支持以太网的交换机/路由器/网关
- **网线**: 连接 IxNetwork 端口到 DUT

### 软件要求

- **IxNetwork 软件**: 版本 8.40+ (推荐 9.00+)
- **Python**: 2.7 或 3.3+
- **ixnetwork-api-py**: 本仓库的库

### DUT 配置

根据 DUT 类型进行配置：

#### 二层交换机
```bash
# 示例：配置两个端口在同一 VLAN
interface eth1
  switchport mode access
  switchport access vlan 10

interface eth2
  switchport mode access
  switchport access vlan 10
```

#### 三层路由器
```bash
# 示例：配置路由
interface eth1
  ip address 192.168.1.1/24

interface eth2
  ip address 192.168.2.1/24

# 添加路由（如果需要）
ip route 192.168.2.0/24 via 192.168.1.1
ip route 192.168.1.0/24 via 192.168.2.1
```

#### TSN 交换机 (IEEE 802.1)
```bash
# 示例：配置时间敏感网络
tsn stream-identification enable
tsn time-aware-scheduling enable
```

## 📝 脚本配置

### 1. 编辑配置参数

打开 `someip_dut_forwarding_test.py`，修改配置区域：

```python
# ============ 配置区域 - 根据实际环境修改 ============
IXNETWORK_SERVER = '192.168.1.100'  # IxNetwork TCL Server IP
IXNETWORK_PORT = 8009                # TCL Server 端口
CHASSIS_IP = '192.168.1.100'         # 机箱 IP
CARD = 1                             # 板卡号
PORT1 = 1                            # 发送端口
PORT2 = 2                            # 接收端口

# DUT 两侧的 IP 配置
SRC_IP = '192.168.1.10'              # 端口1 IP
SRC_MAC = '00:11:22:33:44:55'        # 端口1 MAC
DST_IP = '192.168.2.10'              # 端口2 IP
DST_MAC = '00:AA:BB:CC:DD:EE'        # 端口2 MAC

# SOME/IP 配置
SOMEIP_SERVICE_ID = 0x1234           # 服务ID
SOMEIP_METHOD_ID = 0x0001            # 方法ID
SOMEIP_PORT = 30509                  # UDP 端口

# 流量配置
FRAME_RATE = 100                     # 帧/秒
FRAME_COUNT = 1000                   # 总帧数
```

### 2. SOME/IP 消息格式

脚本自动生成标准的 SOME/IP 消息头（16字节）：

```
+0x00: Service ID (2 bytes)      - 服务标识
+0x02: Method ID (2 bytes)       - 方法标识
+0x04: Length (4 bytes)          - 消息长度
+0x08: Client ID (2 bytes)       - 客户端标识
+0x0A: Session ID (2 bytes)      - 会话标识
+0x0C: Protocol Version (1 byte) - 协议版本 (0x01)
+0x0D: Interface Version (1 byte)- 接口版本
+0x0E: Message Type (1 byte)     - 消息类型 (REQUEST=0x00)
+0x0F: Return Code (1 byte)      - 返回码 (OK=0x00)
+0x10+: Payload (可变长度)       - 有效载荷
```

示例消息：
```
Service ID:   0x1234
Method ID:    0x0001
Payload:      "Hello SOME/IP Test"
完整消息 (Hex): 12340001...
```

## 🚀 运行测试

### 方法 1: 直接运行

```bash
cd /home/user/ixnetwork-api-py
python someip_dut_forwarding_test.py
```

### 方法 2: 使用 Python 3

```bash
python3 someip_dut_forwarding_test.py
```

### 预期输出

```
======================================================================
SOME/IP DUT 转发测试
======================================================================

配置摘要:
  IxNetwork Server: 192.168.1.100:8009
  物理端口: 192.168.1.100 Card1 Port1 <-> Port2
  源地址: 192.168.1.10 (00:11:22:33:44:55)
  目标地址: 192.168.2.10 (00:AA:BB:CC:DD:EE)
  SOME/IP: Service=0x1234, Method=0x0001
  流量: 100 fps, 1000 frames
======================================================================
连接到 IxNetwork 服务器: 192.168.1.100:8009
连接成功！

清理配置...
添加虚拟端口...
分配物理端口...
端口分配完成: Port1=1, Port2=2

配置网络拓扑...
配置以太网层...
配置 IPv4 层...
拓扑配置完成: 192.168.1.10 -> 192.168.2.10

创建 SOME/IP 流量...
SOME/IP 消息 (Hex): 12340001000000180001000101010000...
SOME/IP 消息长度: 34 bytes
✓ SOME/IP 流量创建完成
  - 服务ID: 0x1234
  - 方法ID: 0x0001
  - 速率: 100 fps
  - 总帧数: 1000

启动所有协议...
协议启动完成

启动流量发送...
流量已启动

获取流量统计...
=== Traffic Item Statistics ===
Traffic Item    Tx Frames   Rx Frames   Loss %
SOME/IP Traffic    1000        1000        0.00

=== Port Statistics ===
Port Name       Frames Tx   Frames Rx   Bytes Tx   Bytes Rx
Port1               1000          0      68000          0
Port2                  0       1000          0      68000

停止流量...
流量已停止

断开 IxNetwork 连接...
测试完成!

======================================================================
测试成功完成!
======================================================================
```

## 📊 测试场景

### 场景 1: 基本转发验证

**目标**: 验证 DUT 是否正确转发所有 SOME/IP 数据包

```python
FRAME_RATE = 100      # 低速率，避免拥塞
FRAME_COUNT = 1000
```

**验证标准**:
- ✅ Rx Frames = Tx Frames
- ✅ Loss % = 0.00%
- ✅ 无错误帧

### 场景 2: 性能测试（RFC 2544 Throughput）

**目标**: 测量 DUT 的最大吞吐量

```python
# 逐步增加速率直到出现丢包
FRAME_RATE = [100, 1000, 10000, 100000, 1000000]
FRAME_COUNT = 10000
```

**验证标准**:
- 找到零丢包的最大帧速率
- 记录最大吞吐量 (Mbps)

### 场景 3: 延迟测试

**目标**: 测量端到端延迟

**配置**: 需要硬件支持时间戳

**验证标准**:
- 最小延迟
- 平均延迟
- 最大延迟
- 延迟抖动

### 场景 4: 不同 SOME/IP 服务测试

**目标**: 验证 DUT 对不同 SOME/IP 服务的处理

```python
# 测试多个服务
test_cases = [
    {'service_id': 0x1234, 'method_id': 0x0001},  # 服务1
    {'service_id': 0x5678, 'method_id': 0x0002},  # 服务2
    {'service_id': 0xABCD, 'method_id': 0x0003},  # 服务3
]
```

### 场景 5: 混合流量测试

**目标**: 同时发送 SOME/IP 和其他协议流量

```python
# 创建多个流量项
# - SOME/IP (Service ID 0x1234)
# - SOME/IP (Service ID 0x5678)
# - 普通 UDP 流量
# - TCP 流量
```

## 🔍 故障排查

### 问题 1: 连接失败

```
错误: Connection refused to 192.168.1.100:8009
```

**解决方案**:
1. 检查 IxNetwork TCL Server 是否运行
2. 检查 IP 地址和端口是否正确
3. 检查防火墙设置

### 问题 2: 端口分配失败

```
错误: Port assignment failed
```

**解决方案**:
1. 检查机箱 IP、卡号、端口号是否正确
2. 确认端口没有被其他会话占用
3. 检查端口连接状态

### 问题 3: 收不到数据包

```
Port2: Frames Rx = 0
```

**排查步骤**:

1. **检查物理连接**
   ```bash
   # 在 DUT 上检查接口状态
   ip link show
   ethtool eth1
   ethtool eth2
   ```

2. **检查 DUT 转发配置**
   ```bash
   # 查看 MAC 地址表
   bridge fdb show

   # 查看路由表
   ip route show

   # 检查防火墙规则
   iptables -L -n -v
   ```

3. **使用 tcpdump 抓包**
   ```bash
   # 在 DUT 的入口接口抓包
   tcpdump -i eth1 -nn udp port 30509

   # 在 DUT 的出口接口抓包
   tcpdump -i eth2 -nn udp port 30509
   ```

4. **检查 IP 配置**
   - 确认 IxNetwork 端口 IP 与 DUT 在同一子网
   - 或者 DUT 已正确配置路由

### 问题 4: SOME/IP 消息格式错误

**验证工具**:

使用 Wireshark 查看捕获的数据包：

```bash
# 在 DUT 上捕获并保存
tcpdump -i eth1 -w someip_capture.pcap udp port 30509

# 使用 Wireshark 打开 someip_capture.pcap
# 应用 SOME/IP 解析器查看消息格式
```

## 📈 高级用法

### 使用 vsomeip 验证

如果想验证 SOME/IP 消息的正确性，可以在 DUT 或另一台机器上运行 vsomeip：

```bash
# 1. 克隆 vsomeip
git clone https://github.com/COVESA/vsomeip.git
cd vsomeip
mkdir build && cd build
cmake ..
make -j$(nproc)

# 2. 创建配置文件 vsomeip.json
cat > vsomeip.json <<EOF
{
    "unicast": "192.168.2.10",
    "services": [
        {
            "service": "0x1234",
            "instance": "0x5678",
            "unreliable": "30509"
        }
    ]
}
EOF

# 3. 运行示例服务
export VSOMEIP_CONFIGURATION=./vsomeip.json
./examples/response_sample
```

### 结合 Scapy 分析

```python
from scapy.all import *

# 读取捕获文件
packets = rdpcap('someip_capture.pcap')

# 分析 SOME/IP 消息
for pkt in packets:
    if UDP in pkt and pkt[UDP].dport == 30509:
        payload = bytes(pkt[UDP].payload)
        service_id = int.from_bytes(payload[0:2], 'big')
        method_id = int.from_bytes(payload[2:4], 'big')
        print(f"SOME/IP: Service=0x{service_id:04X}, Method=0x{method_id:04X}")
```

## 📚 参考资料

### SOME/IP 规范
- **AUTOSAR SOME/IP**: https://www.autosar.org/
- **SOME/IP Protocol Specification**: AUTOSAR_PRS_SOMEIPProtocol.pdf

### IxNetwork 文档
- **IxNetwork API 参考**: https://support.ixiacom.com/
- **REST API 文档**: https://openixia.github.io/ixnetwork_restpy/

### 测试标准
- **RFC 2544**: Benchmarking Methodology for Network Interconnect Devices
- **RFC 2889**: Benchmarking Methodology for LAN Switching Devices
- **IEEE 802.1**: Time-Sensitive Networking (TSN)

## 🛠️ 下一步

1. **扩展测试用例**
   - 添加 SOME/IP Service Discovery (SD) 测试
   - 测试 SOME/IP over TCP
   - 测试事件/通知消息

2. **自动化测试**
   - 集成到 CI/CD 流程
   - 生成测试报告
   - 自动判断通过/失败

3. **压力测试**
   - 大量并发流
   - 不同帧大小
   - 突发流量

4. **协议一致性测试**
   - 购买 IxANVL SOME/IP 测试套件
   - 运行 TC8 一致性测试

---

**有问题？** 请参考：
- IxNetwork 用户手册
- AUTOSAR 规范文档
- 或联系技术支持
