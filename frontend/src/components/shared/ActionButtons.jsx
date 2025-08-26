import React from 'react';
import { Button, Space } from 'antd';

const ActionButtons = ({ onEdit, onDelete, onToggle, record }) => {
  return (
    <Space size="middle">
      {onEdit && (
        <Button type="link" onClick={() => onEdit(record)}>
          编辑
        </Button>
      )}
      {onToggle && (
        <Button type="link" onClick={() => onToggle(record)}>
          切换状态
        </Button>
      )}
      {onDelete && (
        <Button type="link" danger onClick={() => onDelete(record)}>
          删除
        </Button>
      )}
    </Space>
  );
};

export default ActionButtons;