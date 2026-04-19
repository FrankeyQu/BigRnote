from cli.services.justone_client import JustOneClient

print('=' * 70)
print('最终完整测试：所有小红书API端点')
print('=' * 70)

client = JustOneClient()

results = []

# 1. 测试搜索笔记
print('\n[1/5] 测试搜索笔记...')
try:
    notes = client.search_xiaohongshu_notes('珍珠', page=1, page_size=3)
    if len(notes) > 0:
        print(f'    ✅ 成功，返回 {len(notes)} 条')
        results.append(('搜索笔记', True))
    else:
        print(f'    ⚠️ 成功但返回0条')
        results.append(('搜索笔记', True))
except Exception as e:
    print(f'    ❌ 失败: {str(e)[:80]}')
    results.append(('搜索笔记', False))

# 2. 测试用户资料
print('\n[2/5] 测试用户资料...')
try:
    profile = client.get_xiaohongshu_user_profile('61930b560000000021029cfd')
    if profile:
        nickname = profile.get('nickname', 'N/A')
        print(f'    ✅ 成功，用户: {nickname}')
        results.append(('用户资料', True))
    else:
        print(f'    ⚠️ 返回None')
        results.append(('用户资料', False))
except Exception as e:
    print(f'    ❌ 失败: {str(e)[:80]}')
    results.append(('用户资料', False))

# 3. 测试笔记详情
print('\n[3/5] 测试笔记详情...')
try:
    details = client.get_xiaohongshu_note_details('69e3a9e1000000002200f399')
    if details:
        title = details.get('title', 'N/A')
        print(f'    ✅ 成功，标题: {title[:30]}...')
        results.append(('笔记详情', True))
    else:
        print(f'    ⚠️ 返回None')
        results.append(('笔记详情', False))
except Exception as e:
    print(f'    ❌ 失败: {str(e)[:80]}')
    results.append(('笔记详情', False))

# 4. 测试用户笔记列表
print('\n[4/5] 测试用户笔记列表...')
try:
    user_notes = client.get_xiaohongshu_user_notes('61930b560000000021029cfd', page=1, page_size=5)
    print(f'    ✅ 成功，返回 {len(user_notes)} 条')
    results.append(('用户笔记', True))
except Exception as e:
    print(f'    ❌ 失败: {str(e)[:80]}')
    results.append(('用户笔记', False))

# 5. 测试搜索用户
print('\n[5/5] 测试搜索用户...')
try:
    users = client.search_xiaohongshu_users('珍珠', page=1)
    if len(users) > 0:
        first_user = users[0].get('nickname', 'N/A')
        print(f'    ✅ 成功，返回 {len(users)} 条，第一位: {first_user}')
        results.append(('搜索用户', True))
    else:
        print(f'    ⚠️ 成功但返回0条')
        results.append(('搜索用户', True))
except Exception as e:
    print(f'    ❌ 失败: {str(e)[:80]}')
    results.append(('搜索用户', False))

print('\n' + '=' * 70)
print('测试结果汇总')
print('=' * 70)

passed = sum(1 for _, success in results if success)
total = len(results)

for name, success in results:
    status = '✅' if success else '❌'
    print(f'{status} {name}')

print(f'\n通过率: {passed}/{total} ({100*passed//total}%)')

client.close()
