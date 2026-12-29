PYTHON ?= python3
export PYTHONPATH := src

.PHONY: run run-healthy run-buggy verify test clean

run: run-healthy run-buggy verify  ## 一键执行 + 验收

run-healthy:  ## 健康场景（无缺陷）
	$(PYTHON) -m aiqaengine run --scenario healthy --out outputs

run-buggy:  ## 缺陷场景（注入已知缺陷，执行 AI 根因分析）
	$(PYTHON) -m aiqaengine run --scenario buggy --out outputs

verify:  ## 对 outputs 产物执行验收检查
	$(PYTHON) scripts/verify.py

test:  ## 运行仓库自带 pytest（需 pip install -r requirements.txt）
	$(PYTHON) -m pytest tests -q

clean:
	rm -rf outputs .pytest_cache
	find . -type d -name __pycache__ -exec rm -rf {} +
