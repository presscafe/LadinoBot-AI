//+------------------------------------------------------------------+
//|                                                    LadinoBot.mqh |
//|                        Copyright 2016, MetaQuotes Software Corp. |
//|                                             https://www.mql5.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2016, MetaQuotes Software Corp."
#property link      "https://www.mql5.com"
#property version   "1.00"

#include <LadinoBot/Views/LogPanel.mqh>
#include <LadinoBot/Views/LadinoView.mqh>

LogPanel _logs;

class LadinoBot : public LadinoView {
   private:

   public:
      LadinoBot();
      
      void escreverLog(string msg);
      void aoAbrirPosicao();
      void aoFecharPosicao(double saldo);
      void aoAtingirGanhoMax();
      void aoAtingirPerdaMax();
};

LadinoBot::LadinoBot() {
}

void LadinoBot::escreverLog(string msg) {
   _logs.adicionarLog(msg);
}

void LadinoBot::aoAbrirPosicao() {
   _operacaoAtual = SITUACAO_ABERTA;
   tendenciaMudou = false;
   tentativaCandle = true;
}

void LadinoBot::aoFecharPosicao(double saldo) {
   // F1: the position is closed, so the operation state must return to
   // SITUACAO_FECHADA. It previously returned to SITUACAO_ABERTA, which made
   // the bot believe a live position still existed after every stop-out.
   _negociacaoAtual = INDEFINIDA;
   atualizarNegociacaoAtual();
   _operacaoAtual = SITUACAO_FECHADA;

   // A fresh trade must be allowed to arm its break-even/target monitoring
   // even if it re-enters in the same direction as the closed trade.
   _ultimoStopMax = 0;
}

void LadinoBot::aoAtingirGanhoMax() {
   //_logs.adicionarLog("Maximum gains achieved!");
   _logs.adicionarLog(INFO_MAXIMUM_GAIN);
   desativar();
}

void LadinoBot::aoAtingirPerdaMax() {
   //_logs.adicionarLog("Maximum loss achieved!");
   _logs.adicionarLog(INFO_MAXIMUM_LOSS);
   desativar();

}