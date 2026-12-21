"""Validate and merge the versioned base dataset with its cumulative update."""
import copy
import hashlib
import json


def read_dataset(root):
    base_bytes = (root / 'data.json').read_bytes()
    base = json.loads(base_bytes)
    update_path = root / 'data_update.json'
    if not update_path.exists():
        return base
    update = json.loads(update_path.read_text())
    digest = hashlib.sha256(base_bytes).hexdigest()
    if digest == update['materialized_sha256']:
        return base
    if digest != update['base_sha256']:
        raise ValueError('基础数据版本与增量不匹配，请核对仓库数据后再合并。')
    merged = copy.deepcopy(base)
    records = {post['platform'] + ':' + post['id']: post for post in merged['posts']}
    for key, fields in update['post_updates'].items():
        if key not in records:
            raise ValueError('增量修正包含未知帖子：' + key)
        if set(fields) & {'id', 'platform'}:
            raise ValueError('增量不能修改帖子唯一标识。')
        records[key].update(fields)
    for post in update['new_posts']:
        key = post['platform'] + ':' + post['id']
        if key in records:
            raise ValueError('增量包含重复帖子：' + key)
        records[key] = post
    merged['posts'] = list(records.values())
    for collection, key_field in [('brands', 'name'), ('accounts', 'id'), ('creators', 'id')]:
        items = {item[key_field]: item for item in merged[collection]}
        for item in update.get(collection, []):
            items[item[key_field]] = item
        merged[collection] = list(items.values())
    merged['meta'] = update['meta']
    merged['annual_audit'] = update['annual_audit']
    return merged
