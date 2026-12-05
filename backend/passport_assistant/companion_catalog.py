"""Localized companion command acknowledgments."""
TEXT = {
    'en': {'saved': 'Saved. Record {id}.', 'deleted': 'Deleted.', 'missing': 'Record not found.',
           'cleared': 'Cleared.', 'fresh': 'Started a new conversation.', 'empty': 'No records yet.',
           'listed': '{count} records. Most recent: {text}', 'failed': 'Could not save that record.'},
    'zh-CN': {'saved': '记好了，编号{id}。', 'deleted': '已删除。', 'missing': '没有找到这个编号。',
              'cleared': '已清空。', 'fresh': '好的，开始新对话。', 'empty': '目前没有记录。',
              'listed': '共有{count}条，最近一条是：{text}', 'failed': '这次没能保存，请检查记录容量和存储。'},
}

def message(key, locale, **values):
    return TEXT.get(locale, TEXT['en'])[key].format(**values)
