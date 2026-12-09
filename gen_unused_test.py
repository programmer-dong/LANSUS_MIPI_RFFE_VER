import re

def hex_addr_to_int(reg_name):
    """将寄存器名称转换为整数地址（支持十六进制）"""
    match = re.search(r'reg([0-9a-fA-F]+)', reg_name)
    if not match:
        raise ValueError(f"Invalid register name: {reg_name}")
    hex_str = match.group(1)
    return int(hex_str, 16)

def int_to_hex_addr(addr, digits=2):
    """将整数地址转换为寄存器名称（十六进制格式）"""
    hex_str = hex(addr)[2:]
    # 确保十六进制字符串有足够的位数
    if len(hex_str) < digits:
        hex_str = '0' * (digits - len(hex_str)) + hex_str
    return f"reg{hex_str}"

def generate_verilog_tests(reg_list):
    """
    生成Verilog测试代码用于不连续寄存器序列的测试（支持十六进制地址）
    
    参数:
    reg_list: 寄存器名称列表，如 ['reg00', 'reg01', 'reg0a', ...]
    
    返回:
    sequences: 识别的寄存器序列
    verilog_code: 生成的Verilog测试代码
    """
    # 提取寄存器地址并排序
    reg_addrs = []
    addr_to_name = {}
    for name in reg_list:
        addr = hex_addr_to_int(name)
        reg_addrs.append(addr)
        addr_to_name[addr] = name
    
    # 获取最大地址以确定十六进制位数
    max_addr = max(reg_addrs) if reg_addrs else 0
    hex_digits = len(hex(max_addr)[2:]) if max_addr > 0 else 2
    reg_addrs.sort()
    
    # 找出所有不连续的寄存器序列
    sequences = []
    for i in range(len(reg_addrs) - 1):
        addr1 = reg_addrs[i]
        addr2 = reg_addrs[i + 1]
        gap = addr2 - addr1
        
        if gap == 1:  # 连续寄存器，跳过
            continue
        elif gap == 2:  # 缺失一个寄存器
            seq = [
                int_to_hex_addr(addr1, hex_digits),
                int_to_hex_addr(addr1 + 1, hex_digits),
                int_to_hex_addr(addr2, hex_digits)
            ]
            sequences.append(seq)
        else:  # 缺失多个寄存器
            seq = [
                int_to_hex_addr(addr2 - 1, hex_digits),
                int_to_hex_addr(addr2, hex_digits)
            ]
            sequences.append(seq)
    
    # 生成Verilog测试代码
    print("debug_sequences:", sequences)
    verilog_code = ""
    for seq in sequences:
        # 获取序列长度和起始地址
        seq_length = len(seq)
        start_addr = hex_addr_to_int(seq[0])
        
        # 确定长度参数（写入的寄存器数量-1）
        length_param = seq_length - 1
        
        verilog_code += f"\n// Test for sequence: {seq}\n"
        verilog_code += "begin\n"
        verilog_code += "  packet_rand pkt = new();\n"
        verilog_code += "  packet_rand_two pkt2 = new();\n"
        verilog_code += "  for (int i = 0; i < 256; i++) begin\n"
        verilog_code += "    bit [7:0] data = pkt.data_packet;\n"
        verilog_code += "    for (int j = 0; j < 256; j++) begin\n"
        verilog_code += "      bit [829:0] data_unused = pkt2.data_two_packet;\n"
        
        # 写操作
        verilog_code += f"      // Write to registers: {seq}\n"
        verilog_code += f"      ext_reg_write(usid_user, 8'h{start_addr:02x}, 8'h{length_param:02x}, "
        verilog_code += "{data_unused, data});\n"
        
        # 读操作
        verilog_code += f"      // Read from registers: {seq}\n"
        if seq_length == 2:
            # 两个寄存器：第一个不存在，第二个存在
            verilog_code += f"      ext_reg_read_chk(usid_user, 8'h{start_addr:02x}, 8'h{length_param:02x}, "
            verilog_code += "{`NRF, data});\n"
        else:
            # 三个寄存器：第一个存在，第二个不存在，第三个存在
            verilog_code += f"      ext_reg_read_chk(usid_user, 8'h{start_addr:02x}, 8'h{length_param:02x}, "
            verilog_code += "{data, `NRF, data});\n"
        
        verilog_code += "    end\n"
        verilog_code += "  end\n"
        verilog_code += "end\n"
    
    return sequences, verilog_code

def write_to_txt(filename, content):
    """将内容写入到文本文件中"""
    with open(filename, 'w') as f:
        f.write(content)
    print(f"内容已成功写入到 {filename}")

# 示例使用
if __name__ == "__main__":
    # 输入寄存器列表（包含十六进制地址）
    input_list = [
        "reg00", "reg01", "reg03", 
        "reg05", "reg06", "reg09", 
        "reg0a", "reg0f", "reg10"
    ]
    
    print("输入寄存器列表:")
    print(input_list)
    
    # 生成序列和Verilog代码
    sequences, verilog_code = generate_verilog_tests(input_list)
    
    print("\n识别到的寄存器序列:")
    for i, seq in enumerate(sequences):
        print(f"序列 {i+1}: {seq}")
    
    # 创建完整的输出内容
    output_content = "// MIPI寄存器测试代码\n"
    output_content += "// 生成时间: 2023-11-15\n"
    output_content += "// 输入寄存器列表: " + ", ".join(input_list) + "\n\n"
    
    output_content += "// 识别到的寄存器序列:\n"
    for i, seq in enumerate(sequences):
        output_content += f"// 序列 {i+1}: {seq}\n"
    
    output_content += "\n// 生成的Verilog测试代码:\n"
    output_content += verilog_code
    
    # 将结果写入到txt文件
    filename = "mipi_register_tests.txt"
    write_to_txt(filename, output_content)
    
    # 在控制台显示部分内容
    print("\n生成的Verilog测试代码的前1000字符:")
    print(output_content[:1000] + "..." if len(output_content) > 1000 else output_content)
    print(f"\n完整内容已写入到 {filename}")