# configs/

실행 설정을 담습니다. `project.template.yaml`을 복사해 `project.local.yaml`을 만들고 실제 값을 넣으세요.

`project.local.yaml`은 `.gitignore`에 있어 커밋되지 않습니다. **API 키는 이 파일이 아니라 환경변수로 전달합니다.**

재현에 필요한 값(대상 AO, 임계값, 시드)은 템플릿 쪽에도 반영해 두어야 다른 사람이 같은 설정으로 돌릴 수 있습니다.
