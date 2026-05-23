package com.ruoyi.system.service;

import java.util.List;

import com.github.jeffreyning.mybatisplus.service.IMppService;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.domain.AnaPatientQueryList;
import com.ruoyi.system.domain.CheckItemStatistics;

public interface IAnaPatientService extends IMppService<AnaPatient>
{
    /**
     * 查询患者信息
     * 
     * @param id 患者信息主键
     * @return 患者信息
     */
    public AnaPatient selectAnaPatientById(Long id);

    /**
     * 查询患者信息列表
     * 
     * @param anaPatient 患者信息
     * @return 患者信息集合
     */
    public List<AnaPatient> selectAnaPatientList(AnaPatient anaPatient);
    List<AnaPatient> selectAnaPatientsList(AnaPatientQueryList anaPatientQueryList);

    List<AnaPatient> selectAnaPatientsListContrary(AnaPatientQueryList anaPatientQueryList);

    /**
     * 新增患者信息
     * 
     * @param anaPatient 患者信息
     * @return 结果
     */
    public int insertAnaPatient(AnaPatient anaPatient);

    /**
     * 修改患者信息
     * 
     * @param anaPatient 患者信息
     * @return 结果
     */
    public int updateAnaPatient(AnaPatient anaPatient);

    /**
     * 批量删除患者信息
     * 
     * @param ids 需要删除的患者信息主键集合
     * @return 结果
     */
    public int deleteAnaPatientByIds(Long[] ids);

    /**
     * 删除患者信息信息
     * 
     * @param id 患者信息主键
     * @return 结果
     */
    public int deleteAnaPatientById(Long id);

    public java.util.Map getStatistics();

    public CheckItemStatistics[] getCheckItemStatistics();

    int clearDoctor(Long patientId);

    boolean insertAnaPatientBatch(List<AnaPatient> anaPatientList);

    boolean saveOrUpdateBatchByDataSetAndIndex(List<AnaPatient> list);

    List<AnaPatient> selectAnaPatientListUnMarked(AnaPatient anaPatient);
}
