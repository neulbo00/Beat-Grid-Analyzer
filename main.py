from __future__ import annotations
import sys
from beatgrid.startup import configure_startup_logging, show_startup_error

logger, log_path = configure_startup_logging()
try:
    # Configure file logging before importing Qt or other application modules.
    from beatgrid.gui import main
    main()
except Exception as error:
    logger.exception("Application failed during startup or main event loop")
    show_startup_error(
        f"프로그램을 시작하거나 실행하는 중 오류가 발생했습니다.\n\n{error}\n\n오류 기록: {log_path}"
    )
    sys.exit(1)
