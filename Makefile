PYTHON ?= python3
export PYTHONPATH := src

.PHONY: demo demo-healthy demo-buggy verify test clean

demo: demo-healthy demo-buggy verify  ## 一键演示 + 验收

demo-healthy:  ## 健康场景（无缺陷）
	$(PYTHON) -m aitestlab demo --scenario healthy --out demo_out

demo-buggy:  ## 缺陷场景（注入演示缺陷，展示 AI 根因分析）
	$(PYTHON) -m aitestlab demo --scenario buggy --out demo_out

verify:  ## 对 demo_out 产物执行验收检查
	$(PYTHON) scripts/verify_demo.py

test:  ## 运行仓库自带 pytest（需 pip install -r requirements.txt）
	$(PYTHON) -m pytest tests -q

clean:
	rm -rf demo_out .pytest_cache
	find . -type d -name __pycache__ -exec rm -rf {} +
