# syncmac

> 个人文件同步工具 v2.2.4

基于 rsync 的高效文件同步工具，专为 macOS 设计，支持本地备份、远程同步和实时进度显示。

## 特性

- **双向同步** - 通过别名轻松切换同步方向
- **实时进度** - ANSI 动画显示扫描和同步状态
- **智能过滤** - 支持 DOTFILES 模式和自定义排除规则
- **组合目标** - 支持预设的目标组合，一键同步多个目录
- **Dry-run 模式** - 安全预演，避免意外数据损失
- **零依赖 UI** - 使用 ANSI 转义码，无需 Rich 等第三方 UI 库

## 依赖

- Python 3.8+
- rsync（macOS 自带）

## 安装

```bash
# 克隆项目
git clone https://github.com/yourusername/syncmac.git ~/Work/home1/feng/BIN/syncmac

# 设置可执行权限
chmod +x ~/Work/home1/feng/BIN/syncmac/syncmac.py

# 创建别名（推荐）
cd ~/bin
ln -s ~/Work/home1/feng/BIN/syncmac/syncmac.py sb   # 正向同步
ln -s ~/Work/home1/feng/BIN/syncmac/syncmac.py sbr  # 反向同步
```

## 使用方法

### 基本用法

```bash
# 同步默认目标（dotfiles）
python syncmac.py

# 同步指定目标
python syncmac.py -t doc

# 预演模式
python syncmac.py -n -t work

# 使用别名（推荐）
sb -t kernel           # 本地 → 备份
sbr -t teaching        # 备份 → 本地
```

### 命令行选项

| 选项 | 说明 |
|------|------|
| `-n, --dry-run` | 预演模式，不实际执行 |
| `-q, --quiet` | 安静模式，减少输出 |
| `-v, --verbose` | 详细模式，显示调试信息 |
| `-t, -tgt` | 指定同步目标（默认: dot） |
| `-l, --list` | 列出所有可用的同步目标 |
| `-from` | 源路径（可选） |
| `-to` | 目标路径（可选） |

### 同步别名

| 别名 | 同步方向 | 说明 |
|------|----------|------|
| `sb` | 本地 → 备份 | syncmac-backup |
| `sbr` | 备份 → 本地 | syncmac-restore |

## 同步目标

### 组合目标

| 名称 | 包含目标 | 说明 |
|------|----------|------|
| `kernel` | dot, doc, init, lib, pic, res, work | 核心数据 |
| `all` | kernel, journal, movie, opt, elib, teaching | 全部数据 |

### 单个目标

| 名称 | 源路径 | 说明 |
|------|--------|------|
| `dot` | ~/ | DOTFILES 模式，仅同步 .* 文件和目录 |
| `doc` | ~/Documents | 文档目录 |
| `init` | ~/Init | 初始化脚本 |
| `lib` | ~/Library | 用户库（排除 Mobile Documents） |
| `pic` | ~/Pictures | 图片目录 |
| `res` | ~/Research | 研究资料 |
| `work` | ~/Work | 工作目录 |
| `journal` | /JOURNALS | 日志目录 |
| `movie` | /Movies | 电影目录 |
| `opt` | /opt | 可选软件 |
| `elib` | /RDS Library | 电子图书馆 |
| `teaching` | /Teaching | 教学材料 |
| `fengh` | ~/fengh | 用户目录 |

### DOTFILES 模式

`dot` 目标使用特殊的 DOTFILES 模式，仅同步隐藏文件和目录：

- 同步所有 `.*` 文件
- 递归同步所有 `.*` 目录
- 不同步任何正常子目录（Documents、Work 等）
- **保留软链接**：`ln -s` 创建的软链接会被保留为链接，不会拷贝内容
- 实时显示扫描进度

**优化**：直接扫描 `.*` 条目，避免遍历整个目录树，扫描速度提升约 70 倍。

**软链接处理（v2.4.0）**：
- 源端的软链接（如 `~/.emacs.d` → `.emacs.d.rds`）会被完整保留
- 如果备份端已存在同名目录，会被自动替换为软链接
- 软链接指向的文件/目录不会被拷贝
- 递归同步所有 `.*` 目录
- 不同步任何正常子目录（Documents、Work 等）
- 实时显示扫描进度

**优化**：直接扫描 `.*` 条目，避免遍历整个目录树，扫描速度提升约 70 倍。

## 配置

编辑 `syncmac.py` 中的配置常量：

```python
DEFAULT_HOME = "fengh"                    # 默认用户名
DEFAULT_UDIR = "/Users"                   # 用户目录根路径
DEFAULT_UDISK = "/Volumes/BACKUP/MAC"     # 备份磁盘挂载点
```

## 输出示例

```
syncmac v2.3.1
  目标: dot
  源: /Users
  目标: /Volumes/BACKUP/MAC

  正在扫描目录... (1523 个文件, 0.2s)
  最近扫描:
    ./.bashrc
    ./.config/nvim/init.vim
    ./.ssh/config
    ...

  正在同步... (1523 个文件, 12.3s)
  最近同步:
    ./.config/nvim/init.vim
    ./.ssh/config
    ...

  ✓ 同步完成 (1523 个文件, 12.5s)
  ✓ 完成: dot
```

## 故障排除

### rsync code 23

部分文件无法传输（非致命错误）：
- 运行中的应用锁定了文件
- 云存储服务超时
- 符号链接冲突

### 权限错误

确保有源路径的读取权限和目标路径的写入权限。

## 版本历史

- **v2.2.4** (2026-04-21) - 多线程安全修复
   - 修复：添加完整的锁保护显示更新，避免多线程竞争
   - 改进：解决进度行末尾出现多余内容的问题
- **v2.2.3** (2026-04-21) - 进度显示优化
   - 修复：减少进度显示更新频率（200ms 最小间隔）
   - 改进：解决窗口切换时显示多行重复内容的问题
- **v2.2.2** (2026-04-21) - 全局排除规则优化
   - 修复：lib 目标排除 CloudStorage 目录，避免云存储超时
   - 新增：全局排除 Caches 目录（所有任务）
   - 新增：全局排除 __pycache__ 目录（所有任务）
- **v2.2.1** (2026-04-21) - 大文件传输进度
   - 新增：大文件传输时显示实时进度（百分比和速度）
   - 改进：添加 --progress 选项获取实时传输信息
   - 实现：解析 rsync progress 输出，显示当前传输文件
- **v2.2.0** (2026-04-21) - 修复进度显示问题
   - 修复：显示最近同步的5个文件名
   - 修复：一旦开始同步，不再清除前面的输出信息
   - 改进：使用安全的阶段切换逻辑，确保多行显示正确更新

## 许可证

内部使用

## 作者

Hao Feng (F1) © 2020-2026, RDS
