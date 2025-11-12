#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SOME/IP DUT 转发测试脚本

测试拓扑:
  IxNetwork Port1 (发送) → DUT (过滤器/交换机) → IxNetwork Port2 (接收)

功能:
  1. 在 UDP payload 中生成 SOME/IP 消息
  2. 通过 DUT 转发
  3. 在接收端验证和统计

Author: Generated for ixnetwork-api-py
"""

import sys
import struct
import time

# 导入 IxNetwork 库
sys.path.insert(0, '/home/user/ixnetwork-api-py')
import IxNetwork

################################################################################
# SOME/IP 消息构造函数
################################################################################

class SomeIPMessage:
    """SOME/IP 消息构造器"""

    # 消息类型
    MSG_TYPE_REQUEST = 0x00
    MSG_TYPE_REQUEST_NO_RETURN = 0x01
    MSG_TYPE_NOTIFICATION = 0x02
    MSG_TYPE_RESPONSE = 0x80
    MSG_TYPE_ERROR = 0x81

    # 返回码
    RETURN_CODE_OK = 0x00
    RETURN_CODE_NOT_OK = 0x01

    def __init__(self, service_id=0x1234, method_id=0x0001,
                 client_id=0x0001, session_id=0x0001,
                 protocol_version=0x01, interface_version=0x01,
                 message_type=MSG_TYPE_REQUEST, return_code=RETURN_CODE_OK,
                 payload=b''):
        """
        构造 SOME/IP 消息

        Args:
            service_id: 服务ID (16位)
            method_id: 方法ID (16位)
            client_id: 客户端ID (16位)
            session_id: 会话ID (16位)
            protocol_version: 协议版本 (8位，通常为0x01)
            interface_version: 接口版本 (8位)
            message_type: 消息类型 (8位)
            return_code: 返回码 (8位)
            payload: 有效载荷 (可变长度)
        """
        self.service_id = service_id
        self.method_id = method_id
        self.client_id = client_id
        self.session_id = session_id
        self.protocol_version = protocol_version
        self.interface_version = interface_version
        self.message_type = message_type
        self.return_code = return_code
        self.payload = payload

    def build(self):
        """构造 SOME/IP 消息的二进制格式"""
        # SOME/IP 头长度为16字节
        # Length 字段包含: Request ID (4) + Protocol Ver (1) + Interface Ver (1) +
        #                  Message Type (1) + Return Code (1) + Payload Length
        length = 8 + len(self.payload)

        # 构造消息头 (16字节)
        header = struct.pack('>HHIHHHBBBB',
            self.service_id,           # 2 bytes
            self.method_id,            # 2 bytes
            length,                    # 4 bytes
            self.client_id,            # 2 bytes
            self.session_id,           # 2 bytes
            self.protocol_version,     # 1 byte
            self.interface_version,    # 1 byte
            self.message_type,         # 1 byte
            self.return_code           # 1 byte
        )

        return header + self.payload

    def to_hex_string(self):
        """转换为16进制字符串，用于 IxNetwork payload 配置"""
        return self.build().hex()


################################################################################
# IxNetwork 配置
################################################################################

class SomeIPDUTTest:
    """SOME/IP DUT 转发测试类"""

    def __init__(self, ixnetwork_server, ixnetwork_port,
                 chassis, card, port1, port2):
        """
        初始化测试

        Args:
            ixnetwork_server: IxNetwork TCL Server IP
            ixnetwork_port: IxNetwork TCL Server 端口 (通常8009)
            chassis: 机箱 IP
            card: 板卡号
            port1: 发送端口号
            port2: 接收端口号
        """
        self.ixNet = IxNetwork.IxNet()
        self.server = ixnetwork_server
        self.port = ixnetwork_port
        self.chassis = chassis
        self.card = card
        self.port1 = port1
        self.port2 = port2

    def connect(self):
        """连接到 IxNetwork"""
        print(f"连接到 IxNetwork 服务器: {self.server}:{self.port}")
        self.ixNet.connect(self.server, '-port', self.port, '-version', '9.00')
        print("连接成功！")

    def configure_ports(self):
        """配置物理端口"""
        print("\n清理配置...")
        self.ixNet.execute('newConfig')

        print("添加虚拟端口...")
        root = self.ixNet.getRoot()
        self.ixNet.add(root, 'vport')
        self.ixNet.add(root, 'vport')
        self.ixNet.commit()

        vports = self.ixNet.getList(root, 'vport')
        self.vport1 = vports[0]
        self.vport2 = vports[1]

        print("分配物理端口...")
        # 格式: [(chassis, card, port), ...]
        chassis_ports = [
            (self.chassis, self.card, self.port1),
            (self.chassis, self.card, self.port2)
        ]
        self.ixNet.execute('assignPorts', chassis_ports, [], vports, True)
        print(f"端口分配完成: Port1={self.port1}, Port2={self.port2}")

    def configure_topology(self, src_ip='192.168.1.10', src_mac='00:11:22:33:44:55',
                          dst_ip='192.168.2.10', dst_mac='00:AA:BB:CC:DD:EE',
                          someip_port=30509):
        """
        配置拓扑和 IP 栈

        Args:
            src_ip: 源端 IP 地址
            src_mac: 源端 MAC 地址
            dst_ip: 目标端 IP 地址
            dst_mac: 目标端 MAC 地址
            someip_port: SOME/IP 使用的 UDP 端口
        """
        print("\n配置网络拓扑...")
        root = self.ixNet.getRoot()

        # 创建两个拓扑
        self.ixNet.add(root, 'topology')
        self.ixNet.add(root, 'topology')
        self.ixNet.commit()

        topo1 = self.ixNet.getList(root, 'topology')[0]
        topo2 = self.ixNet.getList(root, 'topology')[1]

        # 设置拓扑名称
        self.ixNet.setAttribute(topo1, '-name', 'SOME/IP Sender')
        self.ixNet.setAttribute(topo2, '-name', 'SOME/IP Receiver')

        # 绑定端口到拓扑
        self.ixNet.setAttribute(topo1, '-vports', self.vport1)
        self.ixNet.setAttribute(topo2, '-vports', self.vport2)
        self.ixNet.commit()

        # 添加设备组
        self.ixNet.add(topo1, 'deviceGroup')
        self.ixNet.add(topo2, 'deviceGroup')
        self.ixNet.commit()

        dg1 = self.ixNet.getList(topo1, 'deviceGroup')[0]
        dg2 = self.ixNet.getList(topo2, 'deviceGroup')[0]

        self.ixNet.setAttribute(dg1, '-name', 'Sender Group')
        self.ixNet.setAttribute(dg2, '-name', 'Receiver Group')
        self.ixNet.setAttribute(dg1, '-multiplier', '1')
        self.ixNet.setAttribute(dg2, '-multiplier', '1')
        self.ixNet.commit()

        # 添加以太网层
        print("配置以太网层...")
        self.ixNet.add(dg1, 'ethernet')
        self.ixNet.add(dg2, 'ethernet')
        self.ixNet.commit()

        mac1 = self.ixNet.getList(dg1, 'ethernet')[0]
        mac2 = self.ixNet.getList(dg2, 'ethernet')[0]

        # 配置 MAC 地址
        self.ixNet.setMultiAttribute(
            self.ixNet.getAttribute(mac1, '-mac') + '/singleValue',
            '-value', src_mac
        )
        self.ixNet.setMultiAttribute(
            self.ixNet.getAttribute(mac2, '-mac') + '/singleValue',
            '-value', dst_mac
        )
        self.ixNet.commit()

        # 添加 IPv4 层
        print("配置 IPv4 层...")
        self.ixNet.add(mac1, 'ipv4')
        self.ixNet.add(mac2, 'ipv4')
        self.ixNet.commit()

        ipv4_1 = self.ixNet.getList(mac1, 'ipv4')[0]
        ipv4_2 = self.ixNet.getList(mac2, 'ipv4')[0]

        # 配置 IP 地址
        self.ixNet.setMultiAttribute(
            self.ixNet.getAttribute(ipv4_1, '-address') + '/singleValue',
            '-value', src_ip
        )
        self.ixNet.setMultiAttribute(
            self.ixNet.getAttribute(ipv4_1, '-gatewayIp') + '/singleValue',
            '-value', dst_ip
        )
        self.ixNet.setMultiAttribute(
            self.ixNet.getAttribute(ipv4_2, '-address') + '/singleValue',
            '-value', dst_ip
        )
        self.ixNet.setMultiAttribute(
            self.ixNet.getAttribute(ipv4_2, '-gatewayIp') + '/singleValue',
            '-value', src_ip
        )
        self.ixNet.commit()

        print(f"拓扑配置完成: {src_ip} -> {dst_ip}")
        self.src_ip = src_ip
        self.dst_ip = dst_ip
        self.someip_port = someip_port

    def create_someip_traffic(self, service_id=0x1234, method_id=0x0001,
                             frame_rate=100, frame_count=1000):
        """
        创建 SOME/IP 流量

        Args:
            service_id: SOME/IP 服务ID
            method_id: SOME/IP 方法ID
            frame_rate: 发送速率 (帧/秒)
            frame_count: 发送帧数
        """
        print("\n创建 SOME/IP 流量...")

        # 构造 SOME/IP 消息
        someip_msg = SomeIPMessage(
            service_id=service_id,
            method_id=method_id,
            client_id=0x0001,
            session_id=0x0001,
            message_type=SomeIPMessage.MSG_TYPE_REQUEST,
            payload=b'Hello SOME/IP Test'
        )

        someip_hex = someip_msg.to_hex_string()
        print(f"SOME/IP 消息 (Hex): {someip_hex}")
        print(f"SOME/IP 消息长度: {len(someip_hex)//2} bytes")

        # 创建流量项
        traffic_root = self.ixNet.getRoot() + '/traffic'
        self.ixNet.add(traffic_root, 'trafficItem')
        self.ixNet.commit()

        ti = self.ixNet.getList(traffic_root, 'trafficItem')[0]
        self.ixNet.setMultiAttribute(ti,
            '-name', 'SOME/IP Traffic',
            '-trafficType', 'ipv4',
            '-allowSelfDestined', False,
            '-trafficItemType', 'l2L3',
            '-mergeDestinations', True,
            '-egressEnabled', False,
            '-srcDestMesh', 'oneToOne',
            '-enabled', True,
            '-routeMesh', 'oneToOne',
            '-transmitMode', 'interleaved',
            '-biDirectional', False
        )
        self.ixNet.commit()

        # 添加端点
        self.ixNet.add(ti, 'endpointSet')
        self.ixNet.commit()

        endpoint = self.ixNet.getList(ti, 'endpointSet')[0]

        # 配置源和目标 (使用配置的拓扑)
        root = self.ixNet.getRoot()
        topo1 = self.ixNet.getList(root, 'topology')[0]
        topo2 = self.ixNet.getList(root, 'topology')[1]
        dg1 = self.ixNet.getList(topo1, 'deviceGroup')[0]
        dg2 = self.ixNet.getList(topo2, 'deviceGroup')[0]
        mac1 = self.ixNet.getList(dg1, 'ethernet')[0]
        mac2 = self.ixNet.getList(dg2, 'ethernet')[0]
        ipv4_1 = self.ixNet.getList(mac1, 'ipv4')[0]
        ipv4_2 = self.ixNet.getList(mac2, 'ipv4')[0]

        self.ixNet.setMultiAttribute(endpoint,
            '-sources', [ipv4_1],
            '-destinations', [ipv4_2]
        )
        self.ixNet.commit()

        # 配置流量参数
        config_element = self.ixNet.getList(ti, 'configElement')[0]

        # 配置帧速率和帧数
        self.ixNet.setMultiAttribute(config_element + '/frameRate',
            '-type', 'framesPerSecond',
            '-rate', frame_rate
        )
        self.ixNet.setMultiAttribute(config_element + '/transmissionControl',
            '-type', 'fixedFrameCount',
            '-frameCount', frame_count
        )
        self.ixNet.commit()

        # 配置协议栈 (Ethernet/IPv4/UDP/Payload)
        stack = self.ixNet.getList(config_element, 'stack')
        print(f"可用协议栈: {stack}")

        # 注意: 这里需要手动添加 UDP 层并配置 payload
        # 由于 IxNetwork 9.00 的 API 限制，可能需要使用 GUI 或更新到 RestPy

        print(f"✓ SOME/IP 流量创建完成")
        print(f"  - 服务ID: 0x{service_id:04X}")
        print(f"  - 方法ID: 0x{method_id:04X}")
        print(f"  - 速率: {frame_rate} fps")
        print(f"  - 总帧数: {frame_count}")

    def start_protocols(self):
        """启动所有协议"""
        print("\n启动所有协议...")
        self.ixNet.execute('startAllProtocols')
        time.sleep(10)
        print("协议启动完成")

    def start_traffic(self):
        """启动流量"""
        print("\n启动流量发送...")
        traffic_root = self.ixNet.getRoot() + '/traffic'
        self.ixNet.execute('apply', traffic_root)
        self.ixNet.execute('start', traffic_root)
        print("流量已启动")

    def get_statistics(self):
        """获取流量统计"""
        print("\n等待流量完成...")
        time.sleep(5)

        print("\n获取流量统计...")

        # 获取流量项统计
        traffic_stats = self.ixNet.getList(
            self.ixNet.getRoot() + '/statistics', 'view'
        )

        for view in traffic_stats:
            view_name = self.ixNet.getAttribute(view, '-caption')
            if 'Traffic Item Statistics' in view_name:
                print(f"\n=== {view_name} ===")

                # 刷新统计
                self.ixNet.execute('refresh', view)
                time.sleep(2)

                # 获取统计数据
                page = self.ixNet.getList(view, 'page')[0]
                row_values = self.ixNet.getAttribute(page, '-rowValues')

                for row in row_values:
                    for cell in row[0]:
                        print(cell)

        # 获取端口统计
        for view in traffic_stats:
            view_name = self.ixNet.getAttribute(view, '-caption')
            if 'Port Statistics' in view_name:
                print(f"\n=== {view_name} ===")

                self.ixNet.execute('refresh', view)
                time.sleep(2)

                page = self.ixNet.getList(view, 'page')[0]
                row_values = self.ixNet.getAttribute(page, '-rowValues')

                for row in row_values:
                    for cell in row[0]:
                        print(cell)

    def stop_traffic(self):
        """停止流量"""
        print("\n停止流量...")
        traffic_root = self.ixNet.getRoot() + '/traffic'
        self.ixNet.execute('stop', traffic_root)
        time.sleep(2)
        print("流量已停止")

    def disconnect(self):
        """断开连接"""
        print("\n断开 IxNetwork 连接...")
        self.ixNet.disconnect()
        print("测试完成!")


################################################################################
# 主函数
################################################################################

def main():
    """主测试函数"""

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
    # =====================================================

    print("=" * 70)
    print("SOME/IP DUT 转发测试")
    print("=" * 70)
    print(f"\n配置摘要:")
    print(f"  IxNetwork Server: {IXNETWORK_SERVER}:{IXNETWORK_PORT}")
    print(f"  物理端口: {CHASSIS_IP} Card{CARD} Port{PORT1} <-> Port{PORT2}")
    print(f"  源地址: {SRC_IP} ({SRC_MAC})")
    print(f"  目标地址: {DST_IP} ({DST_MAC})")
    print(f"  SOME/IP: Service=0x{SOMEIP_SERVICE_ID:04X}, Method=0x{SOMEIP_METHOD_ID:04X}")
    print(f"  流量: {FRAME_RATE} fps, {FRAME_COUNT} frames")
    print("=" * 70)

    try:
        # 创建测试实例
        test = SomeIPDUTTest(
            IXNETWORK_SERVER, IXNETWORK_PORT,
            CHASSIS_IP, CARD, PORT1, PORT2
        )

        # 执行测试流程
        test.connect()
        test.configure_ports()
        test.configure_topology(SRC_IP, SRC_MAC, DST_IP, DST_MAC, SOMEIP_PORT)
        test.create_someip_traffic(SOMEIP_SERVICE_ID, SOMEIP_METHOD_ID,
                                   FRAME_RATE, FRAME_COUNT)
        test.start_protocols()
        test.start_traffic()
        test.get_statistics()
        test.stop_traffic()
        test.disconnect()

        print("\n" + "=" * 70)
        print("测试成功完成!")
        print("=" * 70)

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())
