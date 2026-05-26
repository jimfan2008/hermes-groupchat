import os
import yaml
from pathlib import Path
from typing import Optional, Dict, Any
from ..config import settings


def get_hermes_home_path() -> Path:
    """获取 Hermes 主目录（profiles 的上级目录）"""
    return get_wsl_profiles_path().parent


def get_global_default_config_path() -> Path:
    """获取全局 default 配置文件路径"""
    return get_hermes_home_path() / "config.yaml"


def get_wsl_profiles_path() -> Path:
    """获取 WSL profiles 目录路径"""
    path = settings.HERMES_PROFILES_PATH
    # 如果是在Windows上运行且路径是WSL格式，转换为Windows WSL路径
    import platform
    if platform.system() == 'Windows' and path.startswith('/home/'):
        # 将 /home/jim/.hermes/profiles 转换为 \\wsl.localhost\Ubuntu-24.04\home\jim\.hermes\profiles
        wsl_distro = settings.WSL_DISTRO_NAME
        windows_path = f"\\\\wsl.localhost\\{wsl_distro}{path.replace('/', '\\')}"
        return Path(windows_path)
    return Path(path)


def read_profile_config(profile_name: str) -> Optional[Dict[str, Any]]:
    """读取指定 profile 的 config.yaml 文件"""
    config_path = get_wsl_profiles_path() / profile_name / "config.yaml"
    if profile_name == "default" and not config_path.exists():
        # 兼容 Hermes 全局 default 配置（不在 profiles/default 目录下）
        config_path = get_global_default_config_path()

    try:
        if not config_path.exists():
            return None

        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        return config
    except Exception as e:
        print(f"Error reading config for {profile_name}: {e}")
        return None


def read_profile_soul(profile_name: str) -> Optional[str]:
    """读取指定 profile 的 SOUL.md 文件"""
    soul_path = get_wsl_profiles_path() / profile_name / "SOUL.md"

    try:
        if not soul_path.exists():
            return None

        with open(soul_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 只返回前几行作为个性描述
        lines = content.strip().split('\n')
        # 过滤掉注释行
        meaningful_lines = [line for line in lines if not line.strip().startswith('<!--')]
        return '\n'.join(meaningful_lines[:5]) if meaningful_lines else None
    except Exception as e:
        print(f"Error reading SOUL.md for {profile_name}: {e}")
        return None


def check_gateway_running(profile_name: str) -> bool:
    """检查指定 profile 的 Gateway 是否正在运行"""
    if profile_name == "default":
        hermes_home = get_hermes_home_path()
        state_file = hermes_home / "gateway_state.json"
        pid_file = hermes_home / "gateway.pid"
    else:
        state_file = get_wsl_profiles_path() / profile_name / "gateway_state.json"
        pid_file = get_wsl_profiles_path() / profile_name / "gateway.pid"

    try:
        # 优先检查 gateway_state.json
        if state_file.exists():
            import json
            with open(state_file, 'r') as f:
                state = json.load(f)
            return state.get('gateway_state') == 'running'

        # 回退到检查 pid 文件
        if pid_file.exists():
            with open(pid_file, 'r') as f:
                content = f.read().strip()
            return len(content) > 0

        return False
    except Exception:
        return False


def get_gateway_port_from_config(config: Dict[str, Any]) -> Optional[int]:
    """从配置中提取 Gateway 端口"""
    try:
        port = config.get('platforms', {}).get('api_server', {}).get('extra', {}).get('port')
        return int(port) if port else None
    except (ValueError, TypeError):
        return None


def get_gateway_api_key(config: Dict[str, Any]) -> Optional[str]:
    """从配置中提取 Gateway API Key"""
    try:
        return config.get('platforms', {}).get('api_server', {}).get('key', '')
    except Exception:
        return None


def scan_all_profiles() -> list:
    """扫描所有可用的 profiles"""
    profiles_path = get_wsl_profiles_path()
    profiles = []

    try:
        if not profiles_path.exists():
            print(f"Profiles path does not exist: {profiles_path}")
            return profiles

        existing_names = set()

        # 遍历所有子目录
        for item in profiles_path.iterdir():
            if item.is_dir() and not item.name.startswith('.'):
                profile_name = item.name
                config = read_profile_config(profile_name)

                if config:
                    existing_names.add(profile_name)
                    gateway_port = get_gateway_port_from_config(config)
                    api_key = get_gateway_api_key(config)
                    is_running = check_gateway_running(profile_name)
                    soul = read_profile_soul(profile_name)

                    profiles.append({
                        'name': profile_name,
                        'model_default': config.get('model', {}).get('default'),
                        'model_provider': config.get('model', {}).get('provider'),
                        'gateway_port': gateway_port,
                        'api_key': api_key,
                        'personality': soul,
                        'is_running': is_running,
                        'config_path': str(item / 'config.yaml')
                    })

        # 将全局 default 作为可选 profile 暴露给前端
        if "default" not in existing_names:
            default_config = read_profile_config("default")
            if default_config:
                profiles.append({
                    'name': 'default',
                    'model_default': default_config.get('model', {}).get('default'),
                    'model_provider': default_config.get('model', {}).get('provider'),
                    'gateway_port': get_gateway_port_from_config(default_config),
                    'api_key': get_gateway_api_key(default_config),
                    'personality': None,
                    'is_running': check_gateway_running("default"),
                    'config_path': str(get_global_default_config_path())
                })

    except Exception as e:
        print(f"Error scanning profiles: {e}")

    return profiles
