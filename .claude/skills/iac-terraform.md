# Infrastructure as Code (IaC)

## Capabilities
- Terraform/Pulumi for cloud infrastructure
- Declarative infrastructure management
- State management and locking
- Module design and reusability
- Environment separation strategies
- Drift detection and remediation
- Infrastructure testing and validation

## Analysis
Infrastructure as Code treats infrastructure provisioning as software development, enabling version control, code review, and automated deployment of cloud resources. This skill establishes IaC practices that ensure reproducible, auditable, and consistent infrastructure across environments. Terraform and Pulumi provide declarative infrastructure definitions that abstract cloud provider APIs. State management tracks resource lifecycle and enables collaborative infrastructure changes. Modules promote reusability and standardization. Environment separation prevents configuration drift between dev, staging, and production.

## Implementation Guidelines

### Terraform Project Structure

#### Directory Layout
```
terraform/
├── environments/
│   ├── dev/
│   ├── staging/
│   └── production/
├── modules/
│   ├── kubernetes-cluster/
│   ├── database/
│   └── networking/
└── README.md
```

#### Kubernetes Cluster Module
```hcl
# modules/kubernetes-cluster/main.tf
resource "azurerm_kubernetes_cluster" "main" {
  name                = var.cluster_name
  location            = var.location
  resource_group_name = var.resource_group_name
  dns_prefix          = var.dns_prefix
  kubernetes_version  = var.kubernetes_version

  default_node_pool {
    name                = "default"
    node_count          = var.node_count
    vm_size             = var.vm_size
    enable_auto_scaling = true
    min_count           = var.min_node_count
    max_count           = var.max_node_count
  }

  identity {
    type = "SystemAssigned"
  }

  network_profile {
    network_plugin = "azure"
    network_policy = "calico"
  }
}
```

### State Management

#### Remote State Backend
```hcl
terraform {
  backend "azurerm" {
    resource_group_name  = "terraform-state-rg"
    storage_account_name = "tfstate"
    container_name       = "tfstate"
    key                  = "production.terraform.tfstate"
  }
}
```

### CI/CD Integration

#### GitHub Actions Workflow
```yaml
name: Terraform

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  terraform:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    - name: Setup Terraform
      uses: hashicorp/setup-terraform@v2
    - name: Terraform Init
      run: terraform init
    - name: Terraform Plan
      run: terraform plan
    - name: Terraform Apply
      if: github.ref == 'refs/heads/main'
      run: terraform apply -auto-approve
```

## Production Checklist
- [ ] Remote state backend configured
- [ ] State locking enabled
- [ ] Modules created for reusable components
- [ ] Environment separation implemented
- [ ] Variables and secrets managed securely
- [ ] Validation in CI/CD pipeline
- [ ] Drift detection automated
- [ ] Infrastructure tests written
- [ ] Documentation for modules

## Anti-Patterns to Avoid
- ❌ No remote state (local state files)
- ❌ No state locking (concurrent modification risk)
- ❌ Hardcoded values (use variables)
- ❌ No modules (code duplication)
- ❌ Manual infrastructure changes (drift)
- ❌ Secrets in code (security risk)

## Integration with Project Architecture

### Infrastructure Layers
```yaml
Layer 1: Networking (VPC, subnets, security groups)
Layer 2: Compute (Kubernetes clusters, node pools)
Layer 3: Data (Databases, storage)
Layer 4: Security (Key vaults, identities)
Layer 5: Monitoring (Log Analytics, alerts)
```
