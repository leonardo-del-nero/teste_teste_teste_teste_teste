from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
import json

# Importamos nossos Forms e Models
from .forms import UserRegisterForm, ClienteProfileForm, ParceiroProfileForm, PontoColetaForm, ItemForm
from .models import PontoColeta, Item

# --- Páginas Públicas ---

def home(request):
    return render(request, 'home.html')

def quem_somos(request):
    return render(request, 'quem_somos.html')

def mapa_pontos(request):
    # Pega o termo de busca da URL
    query = request.GET.get('q', '').lower()
    
    # 1. BUSCA BRUTA: Pega TUDO do banco (evita erro de SQL do Djongo com filter complexo)
    todos_pontos = PontoColeta.objects.all()
    
    # 2. FILTRAGEM SEGURA VIA PYTHON:
    pontos_list = []
    
    for p in todos_pontos:
        # Regra 1: Só mostra se estiver ativo
        if not p.ativo:
            continue
            
        adicionar = True
        if query:
            # Verifica se o termo está no nome, endereço ou parceiro
            # Convertendo para string para evitar erros se o campo for nulo
            nome = str(p.nome_local).lower()
            end = str(p.endereco_completo).lower()
            parceiro = str(p.parceiro.nome_fantasia).lower() if p.parceiro else ""
            
            # Se o termo NÃO estiver em nenhum dos campos, marca para não adicionar
            if (query not in nome) and (query not in end) and (query not in parceiro):
                adicionar = False
        
        # Se passou nos filtros, adiciona na lista do mapa
        if adicionar:
            pontos_list.append({
                'name': p.nome_local,
                'lat': p.latitude,
                'lon': p.longitude,
                'desc': p.endereco_completo,
                'parceiro': p.parceiro.nome_fantasia if p.parceiro else "Parceiro"
            })
    
    # Serializa para JSON para o JavaScript ler
    pontos_json = json.dumps(pontos_list)
    
    return render(request, 'pontos_coleta.html', {
        'pontos_json': pontos_json,
        'query': query
    })

# --- Lógica de Cadastro de Usuários ---

def register_cliente(request):
    if request.method == 'POST':
        user_form = UserRegisterForm(request.POST)
        # request.FILES é obrigatório para receber a foto!
        profile_form = ClienteProfileForm(request.POST, request.FILES)
        
        if user_form.is_valid() and profile_form.is_valid():
            user = user_form.save(commit=False)
            user.set_password(user_form.cleaned_data['password'])
            user.save()
            
            cliente = profile_form.save(commit=False)
            cliente.user = user
            cliente.save()
            
            messages.success(request, 'Conta de Cliente criada! Faça login.')
            return redirect('login')
    else:
        user_form = UserRegisterForm()
        profile_form = ClienteProfileForm()
        
    return render(request, 'register_cliente.html', {
        'user_form': user_form, 
        'profile_form': profile_form
    })

def register_parceiro(request):
    if request.method == 'POST':
        user_form = UserRegisterForm(request.POST)
        profile_form = ParceiroProfileForm(request.POST, request.FILES)
        
        if user_form.is_valid() and profile_form.is_valid():
            user = user_form.save(commit=False)
            user.set_password(user_form.cleaned_data['password'])
            user.save()
            
            parceiro = profile_form.save(commit=False)
            parceiro.user = user
            parceiro.save()
            
            messages.success(request, 'Conta de Parceiro criada! Faça login.')
            return redirect('login')
    else:
        user_form = UserRegisterForm()
        profile_form = ParceiroProfileForm()
        
    return render(request, 'register_parceiro.html', {
        'user_form': user_form, 
        'profile_form': profile_form
    })

# --- Área Logada e Gestão ---

@login_required
def dashboard(request):
    if hasattr(request.user, 'perfil_parceiro'):
        parceiro = request.user.perfil_parceiro
        # Traz todos os pontos desse parceiro
        meus_pontos = parceiro.pontos_coleta.all()
        return render(request, 'area_parceiro.html', {
            'parceiro': parceiro, 
            'pontos': meus_pontos
        })
    
    elif hasattr(request.user, 'perfil_cliente'):
        return render(request, 'area_usuario.html', {
            'cliente': request.user.perfil_cliente
        })
    
    return redirect('home')

@login_required
def cadastrar_ponto(request):
    # Verifica se é parceiro
    if not hasattr(request.user, 'perfil_parceiro'):
        return redirect('dashboard')
        
    if request.method == 'POST':
        form = PontoColetaForm(request.POST)
        
        # --- AQUI ESTÁ A MUDANÇA PARA DEBUG ---
        if form.is_valid():
            try:
                ponto = form.save(commit=False)
                ponto.parceiro = request.user.perfil_parceiro
                ponto.save()
                messages.success(request, 'Ponto de coleta salvo com sucesso!')
                return redirect('dashboard')
            except Exception as e:
                # Se der erro no banco (Djongo), mostra aqui
                print(f"ERRO AO SALVAR NO BANCO: {e}")
                messages.error(request, f"Erro de Banco de Dados: {e}")
        else:
            # Se o formulário for inválido (ex: vírgula em vez de ponto), mostra aqui
            print("ERRO DE VALIDAÇÃO:", form.errors)
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"Erro no campo '{field}': {error}")
        # --------------------------------------
            
    else:
        form = PontoColetaForm()
        
    return render(request, 'cadastrar_ponto.html', {'form': form})


@login_required
def adicionar_item(request):
    if not hasattr(request.user, 'perfil_parceiro'):
        return redirect('dashboard')
    
    parceiro = request.user.perfil_parceiro
    
    # CORREÇÃO: Verifica se existem pontos antes de deixar cadastrar item
    if not parceiro.pontos_coleta.exists():
        messages.warning(request, "Você precisa criar um Ponto de Coleta antes de registrar itens!")
        return redirect('cadastrar_ponto')

    if request.method == 'POST':
        form = ItemForm(request.user, request.POST)
        if form.is_valid():
            item = form.save()
            
            # Atualiza contador do ponto
            ponto = item.ponto_coleta
            if ponto:
                ponto.itens_coletados_total += 1
                ponto.save()
            
            # Atualiza pontos do parceiro (Ex: +10 por item)
            parceiro.pontos_acumulados += 10 
            parceiro.save()
                
            messages.success(request, f'Item "{item.modelo}" registrado!')
            return redirect('dashboard')
    else:
        form = ItemForm(request.user)
    
    return render(request, 'adicionar_item.html', {'form': form})

@login_required
def remover_item(request, item_id):
    try:
        item = Item.objects.get(pk=item_id)
        if item.ponto_coleta.parceiro.user == request.user:
            ponto = item.ponto_coleta
            item.delete()
            if ponto.itens_coletados_total > 0:
                ponto.itens_coletados_total -= 1
                ponto.save()
            messages.success(request, 'Item removido.')
        else:
            messages.error(request, 'Sem permissão.')
    except Item.DoesNotExist:
        messages.error(request, 'Item não encontrado.')
    
    return redirect('dashboard')
