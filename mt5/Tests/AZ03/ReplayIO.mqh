#ifndef AZ03_REPLAY_IO_MQH
#define AZ03_REPLAY_IO_MQH
// Binary doubles and signed64 integers preserve original values/lexemes exactly.
// Explicit allocation/file budgets bound this offline test decoder; Restore still
// enforces the production module's stronger semantic bounds transactionally.
class CAZReplayIO
{
private:
   int m_handle; bool m_read,m_good;
   bool Available(const ulong n)
   { if(!m_good || (m_read && (FileTell(m_handle)>FileSize(m_handle) || n>FileSize(m_handle)-FileTell(m_handle)))) { m_good=false; return false; } return true; }
public:
   CAZReplayIO() { m_handle=INVALID_HANDLE; m_read=false; m_good=false; }
   ~CAZReplayIO() { Close(); }
   bool Open(const string name,const bool reading)
   {
      Close(); m_read=reading;
      m_handle=FileOpen(name,FILE_BIN|FILE_COMMON|(reading ? FILE_READ : FILE_WRITE));
      m_good=m_handle!=INVALID_HANDLE;
      if(m_good && reading && FileSize(m_handle)>67108864) m_good=false;
      return m_good;
   }
   void Close() { if(m_handle!=INVALID_HANDLE) { if(!m_read) FileFlush(m_handle); FileClose(m_handle); m_handle=INVALID_HANDLE; } }
   bool Good() { return m_good; }
   bool Reading() { return m_read; }
   bool End() { return m_good && (!m_read || FileTell(m_handle)==FileSize(m_handle)); }
   bool Long(long &value)
   { if(!Available(8)) return false; if(m_read) value=FileReadLong(m_handle); else m_good=FileWriteLong(m_handle,value)==8; return m_good; }
   bool Int(int &value)
   { if(!Available(4)) return false; if(m_read) value=FileReadInteger(m_handle,INT_VALUE); else m_good=FileWriteInteger(m_handle,value,INT_VALUE)==4; return m_good; }
   bool Bool(bool &value)
   { int integer=value ? 1 : 0; if(!Int(integer) || integer<0 || integer>1) { m_good=false; return false; } if(m_read) value=integer==1; return m_good; }
   bool Double(double &value)
   { if(!Available(8)) return false; if(m_read) value=FileReadDouble(m_handle); else m_good=FileWriteDouble(m_handle,value)==8; if(!MathIsValidNumber(value)) m_good=false; return m_good; }
   bool Length(int &value)
   { if(!Int(value) || value<0 || value>20000) { m_good=false; return false; } return true; }
   bool Text(string &value)
   {
      uchar bytes[]; int n=0;
      // MQL default NULL string is distinct from an explicitly empty string.
      // Preserve that distinction; normalizing both to length0 corrupts Save.
      if(!m_read && value==NULL) n=-1;
      else if(!m_read && StringLen(value)>0)
      { n=StringToCharArray(value,bytes,0,WHOLE_ARRAY,CP_UTF8)-1; if(n<0) { m_good=false; return false; } }
      if(!Int(n) || n< -1 || n>1048576 || (n>=0 && !Available((ulong)n))) { m_good=false; return false; }
      if(n== -1) { if(m_read) value=NULL; return m_good; }
      if(m_read)
      { if(ArrayResize(bytes,n)!=n || (n>0 && (int)FileReadArray(m_handle,bytes,0,n)!=n)) { m_good=false; return false; }
        value=n==0 ? "" : CharArrayToString(bytes,0,n,CP_UTF8);
        if(n>0) { uchar check[]; int count=StringToCharArray(value,check,0,WHOLE_ARRAY,CP_UTF8)-1;
           if(count!=n) m_good=false; else for(int i=0;i<n;i++) if(check[i]!=bytes[i]) m_good=false; } }
      else if(n>0 && (int)FileWriteArray(m_handle,bytes,0,n)!=n) m_good=false;
      return m_good;
   }
};
#endif
