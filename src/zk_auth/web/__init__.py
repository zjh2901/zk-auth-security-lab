"""Web 管理控制台静态资源包（单页 HTML/CSS/JS，无框架、无外部 CDN）。

本包只包含静态资源，不包含任何 Python 逻辑；服务端通过
``zk_auth.report`` 读取这里的只读快照与静态文件路径，并在 ``zk_auth.api``
中挂载。
"""
