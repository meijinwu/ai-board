"""退出码与错误类型。

退出码分工（与 docs/blueprint/03_AGENT_WORKFLOW.md 权威表一致）：
- 0 成功
- 1 通用错误（state.json 损坏 / schema 非法 / run_id 不符 / 未知字段；round 文件漂移）
- 2 输入校验失败（idea 不存在 / --force 目标不存在或 idea 不一致 / 缺确认参数 / run 无法解析 / --run 路径非法）
- 3 状态前置不满足
- 4 决策校验失败
"""

EXIT_OK = 0
EXIT_GENERAL = 1
EXIT_INPUT = 2
EXIT_STATE = 3
EXIT_DECISION = 4


class AiBoardError(Exception):
    """携带退出码的错误。CLI 层捕获后以该码退出。"""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def input_error(message: str) -> AiBoardError:
    return AiBoardError(EXIT_INPUT, message)


def state_error(message: str) -> AiBoardError:
    return AiBoardError(EXIT_STATE, message)


def decision_error(message: str) -> AiBoardError:
    return AiBoardError(EXIT_DECISION, message)


def general_error(message: str) -> AiBoardError:
    return AiBoardError(EXIT_GENERAL, message)
