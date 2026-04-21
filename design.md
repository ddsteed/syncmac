# syncmac 设计文档

## 概述

syncmac 是一个基于 rsync 的个人文件同步工具，使用 Python 实现。设计目标是提供高效、可靠、易用的文件同步解决方案，特别针对 macOS 环境优化。

## 核心设计原则

1. **简单性** - 最小化依赖，使用标准库和 ANSI 转义码
2. **性能** - 优化文件扫描和传输效率
3. **安全性** - 默认 dry-run 模式，路径验证
4. **可扩展性** - 易于添加新目标和配置

## 架构

```
┌─────────────────────────────────────────────────────────────┐
│                         CLI 层                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │ Argument    │  │ 别名模式     │  │ 环境配置     │         │
│  │ Parser      │  │ 检测         │  │             │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
└─────────┼────────────────┼────────────────┼─────────────────┘
          │                │                │
          ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────┐
│                      主同步流程                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  main()                                             │    │
│  │  1. 检查依赖 (rsync)                                │    │
│  │  2. 解析参数                                        │    │
│  │  3. 验证目标                                        │    │
│  │  4. 验证源路径                                      │    │
│  │  5. 执行同步                                        │    │
│  └─────────────────────────────────────────────────────┘    │
└──────────┬───────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────┐
│                   配置管理层                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ get_target   │  │ get_composite│  │ is_valid     │      │
│  │ _config      │  │ _target      │  │ _target      │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────┐
│                   同步执行层                                 │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  sync_target                                        │    │
│  │  • 解析配置                                          │    │
│  │  • DOTFILES 特殊处理                                 │    │
│  │  • 构建 rsync 命令                                   │    │
│  │  • 执行同步                                          │    │
│  └─────────────────────────────────────────────────────┘    │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  run_composite_target                               │    │
│  │  • 解析组合目标                                      │    │
│  │  • 递归执行子目标                                    │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────┐
│                   进度显示层                                 │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  ProgressDisplay                                    │    │
│  │  • ANSI 转义码渲染                                   │    │
│  │  • 固定位置更新                                      │    │
│  │  • 最近文件队列                                      │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────┐
│                     rsync 进程                              │
└─────────────────────────────────────────────────────────────┘
```

## 核心组件

### 1. ANSI 转义码层

```python
class ANSI:
    RESET = "\033[0m"
    CLEAR_LINE = "\033[2K"
    UP = "\033[1A"
    # ... 颜色代码
```

提供终端控制能力：
- 清除行/移动光标
- 颜色显示（绿色、黄色、青色等）
- 样式控制（粗体、暗色）

### 2. 配置管理

#### 目标配置格式

```python
"source|destination|excludes"
```

- `source`: 源路径（相对或绝对）
- `destination`: 目标路径（可选）
- `excludes`: 排除规则（可选）

#### 特殊标记

- `DOTFILES`: 特殊模式，仅同步隐藏文件
- 空目标: 使用默认路径

### 3. DOTFILES 模式

**设计目标**：仅同步用户主目录下的隐藏文件和目录，避免遍历整个目录树。

**实现**：

```python
def scan_dotfiles_directory(scan_path, base_path):
    """递归扫描 .* 目录，非递归扫描其他目录"""
    entries = os.listdir(scan_path)
    for entry in entries:
        if entry.startswith('.'):
            # 检测软链接
            is_symlink = os.path.islink(full_path)
            is_dir = os.path.isdir(full_path)

            # 关键：只为普通目录添加尾斜杠
            # 软链接不添加尾斜杠，否则 rsync 会跟随链接
            if is_dir and not is_symlink:
                display_path += "/"
```

**软链接处理（v2.4.0 完整修复）**：

在 `--files-from` 模式下，有两个关键点：

1. **尾斜杠处理**（v2.3.3 修复）
- `./.emacs.d/` - 告诉 rsync 这是一个目录，会跟随软链接并复制内容
- `./.emacs.d` - 告诉 rsync 这可能是一个文件或链接，会保留软链接本身

```python
# 正确处理
if is_dir and not is_symlink:
    display_path += "/"  # 只为普通目录添加尾斜杠
```

2. **--delete 选项**（v2.2.0 新增）
- 允许将已存在的目录替换为软链接
- 默认启用，只在真正的远程网络路径（SSH）时禁用

```python
# 默认选项
DEFAULT_RSYNC_OPTS = "-aKz --delete"
```

这确保了：
- `~/.emacs.d` → 软链接保留 ✓
- `~/.config/` → 目录递归同步 ✓
- `~/.bashrc` → 文件同步 ✓
- **已存在的目录会被替换为软链接** ✓

**优化效果（DOTFILES 模式专有）**：
- 扫描时间：从 ~14 秒降至 ~0.2 秒（约 70 倍提升）
- 减少不必要的文件系统遍历（跳过 99% 的非 .* 文件）
- 实时显示扫描进度
- 完整保留软链接结构（包括替换已存在的目录）

### 4. 进度显示系统

#### 固定位置更新（v2.2.0 改进）

使用 ANSI 转义码实现固定位置更新，关键改进：

```python
# 阶段切换检测（在更新 _last_phase 之前）
phase_changed = (phase != self._last_phase and self._last_phase != "")

# 只在同一阶段内清除之前的显示
if not phase_changed and self._lines_printed > 0:
    # 最多清除我们打印的行数（安全限制）
    for _ in range(min(self._lines_printed, 7)):
        print(f"\033[2K\033[1A", end="", flush=True)
```

**关键改进**：
1. **阶段切换检测**：使用 `phase_changed` 标志判断是否从扫描切换到同步
2. **安全清除限制**：只清除实际打印的行数（最多 7 行）
3. **不清除之前阶段的输出**：阶段切换时直接在新行开始显示

#### 显示内容

1. 扫描阶段：
   - 动画 spinner
   - 已扫描文件数
   - 最近扫描的 5 个文件

2. 同步阶段：
   - 动画 spinner
   - 已同步文件数
   - 传输速度（文件/秒）
   - 最近同步的 5 个文件

#### 线程安全

使用 `threading.Lock` 保护共享状态：

```python
with recent_files_lock:
    recent_files.append(display_name)
    scan_count[0] += 1
```

### 5. 同步执行流程

#### 单目标同步

```python
sync_target(name, home, from_path, to_path, ...)
    1. 获取目标配置
    2. 解析源/目标路径
    3. DOTFILES 特殊处理
    4. 构建排除规则
    5. 创建进度显示器
    6. 构建 rsync 命令
    7. 执行同步
    8. 处理返回码
```

#### 组合目标同步

```python
run_composite_target(name, ...)
    1. 获取子目标列表
    2. 遍历子目标
    3. 递归处理嵌套组合
    4. 执行单个目标同步
```

### 6. 路径处理

#### 路径拼接规则

```python
# 绝对路径：base + path
if src_path.startswith('/'):
    full_src = f"{from_path}{src_path}"
# 相对路径：base/path
else:
    full_src = f"{from_path}/{src_path}"
```

#### DOTFILES 尾斜杠

```python
# 确保源路径有尾斜杠
if includes == "DOTFILES" and not full_src.endswith('/'):
    full_src += '/'
```

### 7. rsync 命令构建

#### 默认选项

```python
DEFAULT_RSYNC_OPTS = "-aKz"
```

- `-a`: 归档模式（包含 `-rlptgoD`）
  - `-r`: 递归
  - `-l`: **保留符号链接**（重要！）
  - `-p`: 保留权限
  - `-t`: 保留时间戳
  - `-g`: 保留组
  - `-o`: 保留所有者
  - `-D`: 保留设备文件和特殊文件
- `-K`: **保留指向目录的软链接**（`--keep-dirlinks`）
  - 确保软链接本身被保留，不展开链接
  - 对于 `ln -s` 创建的链接，只保留链接关系
- `-z`: 压缩传输
- `--delete`: **删除目标端源端不存在的文件**（v2.4.0 关键修复）
  - 允许将已存在的目录替换为软链接
  - 对于本地挂载磁盘（如 `/Volumes/BACKUP/MAC`）保留此选项
  - 只对真正的远程网络路径（SSH `user@host:path`）禁用

**关键特性**：完整软链接保留
- 不会拷贝软链接指向的文件内容
- 只保留链接本身
- 适用于 `ln -s` 创建的所有符号链接
- **已存在的目录会被替换为软链接**

#### 网络磁盘优化（v2.2.0 改进）

```python
# 只对真正的远程路径（SSH）移除 --delete
is_remote = re.match(r'.*@.*:', to_path)
if is_remote and '--delete' in rsync_opts:
    rsync_opts = rsync_opts.replace(' --delete', '')
```

## 别名系统

### 检测机制

```python
runname = Path(sys.argv[0]).name

if runname in ("syncmac-backup", "sb"):
    from_path = udir      # 本地
    to_path = udisk       # 备份
elif runname in ("syncmac-restore", "sbr"):
    from_path = udisk     # 备份
    to_path = udir        # 本地
```

### 创建别名

```bash
ln -s syncmac.py sb   # 正向同步
ln -s syncmac.py sbr  # 反向同步
```

## 错误处理

### rsync 退出码

| 代码 | 含义 | 处理 |
|------|------|------|
| 0 | 成功 | 正常完成 |
| 23 | 部分文件无法传输 | 警告 |
| 24 | 部分文件传输错误 | 警告 |
| 其他 | 错误 | 显示错误 |

### 临时文件清理

```python
try:
    # 执行同步
    ...
finally:
    if dotfiles_temp_path:
        os.unlink(dotfiles_temp_path)
```

## 性能优化

### 1. DOTFILES 扫描优化

**问题**：传统方法需要遍历整个目录树。

**解决方案**：仅扫描 `.*` 条目，直接跳过正常目录。

**效果**：**DOTFILES 模式下**扫描速度提升约 70 倍（从 ~14 秒降至 ~0.2 秒）。

**注意**：此优化仅适用于 DOTFILES 模式。普通目录（如 Documents）仍使用完整递归扫描，会导致双重扫描（Python 预扫描 + rsync 扫描），但这是为了显示扫描进度的权衡。

### 2. 固定位置更新

**问题**：频繁的屏幕重绘导致性能下降。

**解决方案**：仅在内容变化时更新显示。

**实现**：使用 hash 判断文件列表是否变化。

### 3. 网络磁盘优化

**问题**：`--delete` 选项在网络磁盘上性能差。

**解决方案**：自动检测网络路径并移除 `--delete`。

## 扩展性

### 添加新目标

```python
def get_target_config(target: str, home: str) -> str:
    configs = {
        "new_target": f"{home}/path|{home}|excludes",
    }
    return configs.get(actual_target, "")
```

### 添加组合目标

```python
def get_composite_target(target: str) -> str:
    composite_targets = {
        "new_composite": "target1 target2 target3",
    }
    return composite_targets.get(target, "")
```

### 添加别名

```python
if runname in ("new-alias", "na"):
    from_path = custom_source
    to_path = custom_destination
```

## 安全考虑

1. **路径验证**：本地源路径在同步前验证存在性
2. **Dry-run 模式**：支持预演，避免意外数据损失
3. **临时文件清理**：确保临时文件列表被删除
4. **远程源跳过验证**：避免不必要的网络请求

## 依赖管理

### 最小依赖原则

- 仅依赖 Python 标准库
- 使用 ANSI 转义码替代 Rich 等第三方 UI 库
- rsync 作为唯一外部依赖

### 依赖检查

```python
def check_dependencies() -> None:
    try:
        subprocess.run(["rsync", "--version"], ...)
    except (subprocess.CalledProcessError, FileNotFoundError):
        die("rsync not found. Please install rsync first.")
```

## 版本历史

- **v2.2.1** (2026-04-21) - 大文件传输进度
  - 新增：大文件传输时显示实时进度（百分比和速度）
  - 改进：添加 --progress 选项获取实时传输信息
  - 实现：解析 rsync progress 输出，显示当前传输文件
- **v2.2.0** (2026-04-21) - 修复进度显示问题
  - 修复：显示最近同步的 5 个文件名
  - 修复：一旦开始同步，不再清除前面的输出信息
  - 改进：使用安全的阶段切换逻辑，确保多行显示正确更新
  - 实现：使用 phase_changed 标志判断阶段切换
  - 实现：限制清除行数为实际打印的行数（最多 7 行）

## 未来改进

1. **配置文件**：支持外部配置文件
2. **并行执行**：组合目标并行同步
3. **增量状态**：记录同步状态，支持增量备份
4. **通知系统**：完成后的系统通知
