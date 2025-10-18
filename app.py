"""
通义千问对话应用 - 后端服务
基于Flask + DashScope SDK
支持：流式输出、上下文记忆、参数可调、系统提示词
"""

from flask import Flask, render_template, request, jsonify, Response, stream_with_context
import dashscope
from dashscope import MultiModalConversation
import os
import json
import requests
import time

app = Flask(__name__)

# 配置API Key（请替换为你自己的API Key）
# 可以通过环境变量或直接设置
dashscope.api_key = os.getenv('DASHSCOPE_API_KEY', 'sk-85eede639d2b4ef8b0b1dfa852ef1725')


@app.route('/')
def index():
    """首页（Landing Page）"""
    return render_template('index.html')


@app.route('/chat')
def chat_page():
    """文本对话页面"""
    return render_template('chat.html')


@app.route('/image')
def image_page():
    """图片生成页面"""
    return render_template('image_gen.html')


@app.route('/video')
def video_page():
    """视频生成页面"""
    return render_template('video_gen.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    """
    对话接口（非流式）- 保留用于兼容
    接收前端的消息和对话历史，调用通义千问API，返回回复
    """
    try:
        # 获取前端发送的数据
        data = request.get_json()
        messages = data.get('messages', [])
        params = data.get('params', {})
        
        if not messages or not messages[-1].get('content', '').strip():
            return jsonify({
                'success': False,
                'error': '消息内容不能为空'
            }), 400
        
        # 调用通义千问API
        response = dashscope.Generation.call(
            model='qwen-turbo',
            messages=messages,
            temperature=params.get('temperature', 0.7),
            max_tokens=params.get('max_tokens', 2048),
            top_p=params.get('top_p', 0.9),
            result_format='message'
        )
        
        # 检查API响应状态
        if response.status_code == 200:
            # 提取AI回复内容
            ai_reply = response.output.choices[0].message.content
            
            return jsonify({
                'success': True,
                'reply': ai_reply
            })
        else:
            # API调用失败
            return jsonify({
                'success': False,
                'error': f'API调用失败：{response.code} - {response.message}'
            }), 500
    
    except Exception as e:
        # 捕获异常
        print(f"错误：{str(e)}")
        return jsonify({
            'success': False,
            'error': f'服务器错误：{str(e)}'
        }), 500


@app.route('/api/chat/stream', methods=['POST'])
def chat_stream():
    """
    流式对话接口
    支持实时返回AI回复内容，提升用户体验
    支持上下文记忆、可调参数、系统提示词
    """
    
    def generate():
        try:
            # 获取前端发送的数据
            data = request.get_json()
            messages = data.get('messages', [])
            params = data.get('params', {})
            system_prompt = data.get('systemPrompt', '').strip()
            
            if not messages or not messages[-1].get('content', '').strip():
                yield f"data: [ERROR]消息内容不能为空\n\n"
                return
            
            # 如果有系统提示词，插入到消息列表开头
            # 但要检查是否已经有system消息，避免重复
            final_messages = []
            has_system = any(msg.get('role') == 'system' for msg in messages)
            
            if system_prompt and not has_system:
                # 在最开头插入系统提示词
                final_messages.append({
                    'role': 'system',
                    'content': system_prompt
                })
            
            # 添加其他消息
            final_messages.extend(messages)
            
            print(f"收到请求 - 消息数: {len(final_messages)}, 参数: {params}")
            if system_prompt:
                print(f"系统提示词: {system_prompt[:50]}...")
            
            # 调用通义千问流式API
            responses = dashscope.Generation.call(
                model='qwen-turbo',
                messages=final_messages,
                temperature=params.get('temperature', 0.7),
                max_tokens=params.get('max_tokens', 2048),
                top_p=params.get('top_p', 0.9),
                result_format='message',
                stream=True,  # 开启流式输出
                incremental_output=True  # 增量输出
            )
            
            # 逐块返回数据
            for response in responses:
                if response.status_code == 200:
                    # 提取增量内容
                    chunk = response.output.choices[0].message.content
                    # 以SSE格式返回
                    yield f"data: {chunk}\n\n"
                else:
                    # 错误处理
                    error_msg = f"API错误：{response.code} - {response.message}"
                    print(f"API错误: {error_msg}")
                    yield f"data: [ERROR]{error_msg}\n\n"
                    break
            
            # 发送结束标记
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            error_msg = f"服务器错误：{str(e)}"
            print(f"流式输出错误：{error_msg}")
            import traceback
            traceback.print_exc()
            yield f"data: [ERROR]{error_msg}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive'
        }
    )


@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    return jsonify({
        'status': 'ok',
        'message': '服务运行正常'
    })


# ==================== 图片生成接口 ====================

@app.route('/api/image/generate', methods=['POST'])
def generate_image():
    """
    图片生成接口（同步）
    使用通义千问qwen-image-plus模型生成图片
    """
    try:
        # 获取请求参数
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        size = data.get('size', '1024x1024')
        style = data.get('style', 'realistic')
        negative_prompt = data.get('negative_prompt', '')
        prompt_extend = data.get('prompt_extend', True)
        watermark = data.get('watermark', True)
        
        # 参数验证
        if not prompt:
            return jsonify({
                'success': False,
                'error': '提示词不能为空',
                'code': 'InvalidParameter'
            }), 400
        
        # 尺寸映射（前端格式 → API格式）
        size_mapping = {
            '512x512': '1328*1328',  # API最小尺寸
            '1024x1024': '1328*1328',
            '1024x1792': '1140*1472',
            '1792x1024': '1664*928'
        }
        api_size = size_mapping.get(size, '1328*1328')
        
        # 风格转换为negative_prompt
        style_prompts = {
            'cartoon': '写实、照片、真实',
            'oil': '卡通、动漫、照片',
            'watercolor': '油画、厚重、立体',
            'sketch': '彩色、色彩丰富',
            'anime': '写实、真实、照片'
        }
        if style in style_prompts and not negative_prompt:
            negative_prompt = style_prompts[style]
        
        print(f"图片生成请求 - Prompt: {prompt[:50]}..., Size: {api_size}")
        
        # 构造消息
        messages = [{
            "role": "user",
            "content": [{"text": prompt}]
        }]
        
        # 调用通义千问图片生成API
        response = MultiModalConversation.call(
            model="qwen-image-plus",
            messages=messages,
            result_format='message',
            stream=False,
            watermark=watermark,
            prompt_extend=prompt_extend,
            negative_prompt=negative_prompt,
            size=api_size
        )
        
        # 处理响应
        if response.status_code == 200:
            # 提取图片URL
            image_url = response.output.choices[0].message.content[0]['image']
            
            # 提取提示词信息（如果有智能改写）
            orig_prompt = prompt
            actual_prompt = prompt  # 默认使用原始提示词
            
            # 提取尺寸信息
            width = response.usage.get('width', 1328)
            height = response.usage.get('height', 1328)
            
            print(f"图片生成成功: {image_url}")
            
            return jsonify({
                'success': True,
                'data': {
                    'image_url': image_url,
                    'orig_prompt': orig_prompt,
                    'actual_prompt': actual_prompt,
                    'width': width,
                    'height': height
                },
                'message': '图片生成成功'
            })
        else:
            # API调用失败
            error_message = f"{response.code}: {response.message}"
            print(f"图片生成失败: {error_message}")
            
            return jsonify({
                'success': False,
                'error': error_message,
                'code': response.code
            }), 500
    
    except Exception as e:
        # 捕获异常
        print(f"图片生成异常: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'error': f'服务器错误：{str(e)}',
            'code': 'InternalError'
        }), 500


# ==================== 视频生成接口 ====================

@app.route('/api/video/generate', methods=['POST'])
def generate_video():
    """
    视频生成接口（异步）- 创建任务
    使用通义万相wan2.5-t2v-preview模型生成视频
    """
    try:
        # 获取请求参数
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        duration = data.get('duration', 5)
        resolution = data.get('resolution', '720p')
        style = data.get('style', 'default')
        prompt_extend = data.get('prompt_extend', True)
        watermark = data.get('watermark', False)
        audio = data.get('audio', True)
        
        # 参数验证
        if not prompt:
            return jsonify({
                'success': False,
                'error': '提示词不能为空',
                'code': 'InvalidParameter'
            }), 400
        
        # 分辨率映射
        resolution_mapping = {
            '480p': '832*480',
            '720p': '1280*720',
            '1080p': '1920*1080'
        }
        api_size = resolution_mapping.get(resolution, '1280*720')
        
        # 风格优化提示词
        style_prefix = {
            'cinematic': '电影质感，专业摄影，',
            'anime': '动漫风格，二次元，',
            'realistic': '超写实，高清晰度，'
        }
        if style in style_prefix:
            prompt = style_prefix[style] + prompt
        
        print(f"视频生成请求 - Prompt: {prompt[:50]}..., Duration: {duration}s, Size: {api_size}")
        
        # 构造请求URL和Headers
        url = 'https://dashscope.aliyuncs.com/api/v1/services/aigc/video-generation/video-synthesis'
        headers = {
            'X-DashScope-Async': 'enable',
            'Authorization': f'Bearer {dashscope.api_key}',
            'Content-Type': 'application/json'
        }
        
        # 构造请求体
        payload = {
            'model': 'wan2.5-t2v-preview',
            'input': {
                'prompt': prompt
            },
            'parameters': {
                'size': api_size,
                'duration': duration,
                'prompt_extend': prompt_extend,
                'watermark': watermark,
                'audio': audio
            }
        }
        
        # 发送HTTP请求创建任务
        response = requests.post(url, headers=headers, json=payload)
        response_data = response.json()
        
        if response.status_code == 200 and 'output' in response_data:
            task_id = response_data['output']['task_id']
            task_status = response_data['output']['task_status']
            
            print(f"视频任务创建成功: {task_id}, 状态: {task_status}")
            
            return jsonify({
                'success': True,
                'data': {
                    'task_id': task_id,
                    'status': task_status
                },
                'message': '任务创建成功，请使用task_id查询结果'
            })
        else:
            # 任务创建失败
            error_code = response_data.get('code', 'Unknown')
            error_message = response_data.get('message', '未知错误')
            print(f"视频任务创建失败: {error_code} - {error_message}")
            
            return jsonify({
                'success': False,
                'error': error_message,
                'code': error_code
            }), 500
    
    except Exception as e:
        print(f"视频生成异常: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'error': f'服务器错误：{str(e)}',
            'code': 'InternalError'
        }), 500


@app.route('/api/video/status/<task_id>', methods=['GET'])
def get_video_status(task_id):
    """
    查询视频生成任务状态
    """
    try:
        print(f"查询视频任务状态: {task_id}")
        
        # 构造请求URL和Headers
        url = f'https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}'
        headers = {
            'Authorization': f'Bearer {dashscope.api_key}'
        }
        
        # 发送HTTP GET请求查询任务
        response = requests.get(url, headers=headers)
        response_data = response.json()
        
        if response.status_code == 200 and 'output' in response_data:
            output = response_data['output']
            task_status = output['task_status']
            
            result = {
                'success': True,
                'data': {
                    'task_id': task_id,
                    'status': task_status
                }
            }
            
            # 根据任务状态返回不同信息
            if task_status == 'SUCCEEDED':
                # 任务成功，返回视频URL
                result['data'].update({
                    'video_url': output.get('video_url', ''),
                    'orig_prompt': output.get('orig_prompt', ''),
                    'actual_prompt': output.get('actual_prompt', ''),
                    'submit_time': output.get('submit_time', ''),
                    'end_time': output.get('end_time', '')
                })
                
                # 使用usage信息
                if 'usage' in response_data:
                    usage = response_data['usage']
                    result['data'].update({
                        'duration': usage.get('video_duration', 5),
                        'resolution': usage.get('video_ratio', '')
                    })
                
                result['message'] = '视频生成成功'
                print(f"任务成功: {task_id}")
                
            elif task_status == 'FAILED':
                # 任务失败
                result['data'].update({
                    'error_code': output.get('code', 'Unknown'),
                    'error_message': output.get('message', '任务执行失败')
                })
                result['message'] = '任务执行失败'
                print(f"任务失败: {task_id}")
                
            elif task_status in ['PENDING', 'RUNNING']:
                # 任务进行中
                result['message'] = '任务处理中'
                
            else:
                # 未知状态
                result['message'] = f'任务状态：{task_status}'
            
            return jsonify(result)
        else:
            # 查询失败
            error_code = response_data.get('code', 'Unknown')
            error_message = response_data.get('message', '任务查询失败')
            
            return jsonify({
                'success': False,
                'error': error_message,
                'code': error_code
            }), 500
    
    except Exception as e:
        print(f"查询任务状态异常: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'error': f'服务器错误：{str(e)}',
            'code': 'InternalError'
        }), 500


if __name__ == '__main__':
    print("=" * 60)
    print("🤖 通义千问 AI 平台启动中...")
    print("=" * 60)
    print("\n可用功能：")
    print("  💬 文本对话   - 智能对话、上下文记忆、系统提示词")
    print("  🎨 图片生成   - 文生图、多风格、高清输出")
    print("  🎬 视频生成   - 文生视频、可调参数、流畅播放")
    print("\n核心特性：")
    print("  ✅ 流式输出")
    print("  ✅ 上下文记忆")
    print("  ✅ 参数可调")
    print("  ✅ 系统提示词")
    print("=" * 60)
    print("\n🌐 访问地址：http://127.0.0.1:5000")
    print("⚡ 按 Ctrl+C 停止服务\n")
    
    # 启动Flask服务器
    app.run(
        host='127.0.0.1',
        port=5000,
        debug=True,  # 开发模式，自动重载
        threaded=True  # 多线程支持
    )
