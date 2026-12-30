# 장준환 | System · Infrastructure · Cloud

시스템·인프라 엔지니어를 목표로 공부하고 있습니다.

Linux를 기반으로 인프라 전반의 기술을 학습하고, 각 구성 요소가 어떻게 연결되어 하나의 서비스를 이루는지 이해하는 데 관심이 있습니다.

장기적으로는 시스템 전체를 이해하고 설계할 수 있는 엔지니어로 성장하고자 합니다.

## Tech Stack

| Category | Technologies |
|---|---|
| System | Linux, systemd |
| Container | Docker, Podman, Compose |
| Orchestration | Kubernetes, kubeadm, kind |
| Network | Nginx, HAProxy, Cilium |
| Storage & DB | NFS CSI, Local PV, PV/PVC, PostgreSQL, SQLite |
| Monitoring & Logging | Prometheus, Grafana, Loki, Alloy |
| CI/CD & GitOps | GitHub Actions, Jenkins, Argo CD, Helm |
| AI Infrastructure | MLflow, FastAPI, PyTorch |

## Projects

### [ZeroDefect](https://github.com/1230seongjun/ksdd2-mlops)

팀 프로젝트 · 제조 이미지 결함 검사 MLOps 서비스

- **1.0** · NHN Cloud VM에 검사 서비스를 배포하고 검사 콘솔과 추론 API를 구현했습니다.
- **2.0** · 다섯 생산라인의 검사 수와 불량률을 표시하고 DEV에서 Grafana 연동과 Loki 로그 조회를 확인했습니다.
- Grafana 상세 패널을 열 때만 데이터를 불러오도록 변경해 관리자 화면 새로고침 시 [브라우저 요청을 101건에서 67건으로 줄였습니다](https://github.com/1230seongjun/ksdd2-mlops/commit/9d7611267d1fd764bc788d71590b6fcd411b5032). DEV에서 변경 전후 각각 5회 측정한 중앙값입니다.

[개인 기여 내역](https://github.com/1230seongjun/ksdd2-mlops/commits/main/?author=junhwan12)

### [ZeroDefect Infrastructure](https://github.com/junhwan12/zerodefect-podman)

개인 프로젝트 · 인프라 심화 및 운영 환경 개선

- Docker Compose로 운영하던 검사 서비스를 kubeadm으로 구축한 Kubernetes 클러스터로 옮겼습니다.
- 외부 접속이 끊겼을 때 HAProxy의 전달 대상을 기존 kind 환경에서 새 웹 Service로 변경하고 HTTP와 HTTPS 모두 200 응답을 확인했습니다.
- PostgreSQL DB 2개를 복원하고 NFS CSI로 연결한 모델 파일 22개의 해시를 원본과 대조했습니다.
- GitHub Actions로 테스트와 API·웹·MLflow 이미지 빌드를 자동화했습니다.

### [TADA MVP](https://github.com/junhwan12/tada-mvp)

개인 프로젝트 · 개발 초기 단계

운행 기록과 지도 데이터를 활용한 기사 운행 지원 서비스

## Learning Projects

- [AI Workout Coach](https://github.com/junhwan12/ai-workout-coach) · 멀티모달 AI 파이프라인 및 GPU 메모리 관리 실습

## Certifications

- 정보처리산업기사
- 데이터분석 준전문가 (ADsP)
