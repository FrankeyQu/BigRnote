# ContentLens VPS 备份说明

> 备份时间：2024-04-18 04:27
> VPS地址：82.156.43.48

---

## 📦 备份内容

### 1. 数据库备份
- **文件**: `database_backup_20260418_042656.dump`
- **位置**: VPS `/home/ubuntu/backups/`
- **大小**: 9.9K
- **格式**: PostgreSQL 自定义格式（-Fc）
- **内容**: 所有表数据（notes, category_stats, diagnosis_history）

### 2. 配置文件备份
- **文件**: `config_backup_20260418.tar.gz`
- **位置**: VPS `/home/ubuntu/`
- **大小**: 522 bytes
- **内容**: 
  - `.env` 配置文件（包含所有API密钥）
  - Nginx配置文件

---

## 🔄 恢复步骤

### 恢复数据库
```bash
# 1. 上传备份文件到VPS
scp database_backup_20260418_042656.dump ubuntu@82.156.43.48:/tmp/

# 2. 停止服务
sudo systemctl stop nginx
pkill -f uvicorn

# 3. 恢复数据库
sudo -u postgres pg_restore -C -d postgres /tmp/database_backup_20260418_042656.dump

# 4. 重启服务
cd /home/ubuntu/backend && source venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 &
cd /home/ubuntu/frontend/.next/standalone && PORT=3000 node server.js &
sudo systemctl start nginx
```

### 恢复配置文件
```bash
# 1. 上传配置文件
scp config_backup_20260418.tar.gz ubuntu@82.156.43.48:/tmp/

# 2. 解压并恢复
ssh ubuntu@82.156.43.48 "sudo tar -xzf /tmp/config_backup_20260418.tar.gz -C /"

# 3. 重启服务
sudo systemctl reload nginx
```

---

## ⚠️ 重要提示

1. **API密钥包含在备份中**，请妥善保管备份文件
2. 备份文件已上传到本地：`D:\PRJ\巨薯\VPS备份\` 目录
3. 建议定期备份，数据库中有实际数据后备份会更重要

---

## 📍 VPS备份文件位置
- 数据库备份：`/home/ubuntu/backups/database_backup_20260418_042656.dump`
- 配置文件：`/home/ubuntu/backups/config_backup_20260418.tar.gz`（或主目录）

## 💾 本地备份位置
所有备份文件已下载到：`D:\PRJ\巨薯\VPS备份\`
